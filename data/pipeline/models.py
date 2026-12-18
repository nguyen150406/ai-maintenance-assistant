"""AMA-30: embedding and reranking models for retrieval experiments, with the prompts each model card asks for and
disk caches, so every passage is encoded and every (query, passage) pair is scored once per model version.

Caches live in eval/cache/ (git-ignored). Their keys include the model revision (commit hash) and every setting that
changes the output (prompt, max length), so a stale vector can never be reused by mistake.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from itertools import pairwise
from pathlib import Path

import numpy as np

from .analyze import WORD, fold, normalize, unaccented_vietnamese
from .common import DATA

CACHE = DATA.parent / "eval" / "cache"
WEB_SEARCH = "Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery:"
# Query and passage prompts from each model card. A wrong prompt does not fail, it silently lowers the scores.
EMBEDDERS = {
    "intfloat/multilingual-e5-small": {"query": "query: ", "passage": "passage: "},
    "intfloat/multilingual-e5-base": {"query": "query: ", "passage": "passage: "},
    "intfloat/multilingual-e5-large": {"query": "query: ", "passage": "passage: "},
    "intfloat/multilingual-e5-large-instruct": {"query": WEB_SEARCH + " ", "passage": ""},
    "BAAI/bge-m3": {"query": "", "passage": ""},
    "Alibaba-NLP/gte-multilingual-base": {"query": "", "passage": "", "trust_remote_code": True},
    "Qwen/Qwen3-Embedding-0.6B": {"query": WEB_SEARCH, "passage": ""},
    "google/embeddinggemma-300m": {"query": "task: search result | query: ", "passage": "title: none | text: "},
}


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def device(name: str = "auto") -> str:
    if name != "auto":
        return name
    import torch

    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


def revision_of(model: str, revision: str | None) -> str:
    """The commit actually loaded: the pinned revision, else the one the local Hugging Face cache resolved."""
    if revision and len(revision) == 40:
        return revision
    if Path(model).is_dir():  # a local fine-tune (F1): its weights' hash stands for the commit
        from .common import sha256_file
        return sha256_file(Path(model) / "model.safetensors")[:40]
    from huggingface_hub import snapshot_download

    return Path(snapshot_download(model, revision=revision, local_files_only=True)).name


def slug(model: str, revision: str, settings: str) -> str:
    return f"{model.replace('/', '--')}@{revision[:12]}-{sha(settings)[:8]}"


class Embedder:
    """encode_queries() is never cached (it is part of query latency); encode_passages() is."""

    def __init__(self, model: str, revision: str | None = None, query_prefix: str | None = None,
                 passage_prefix: str | None = None, max_seq_length: int | None = None, batch_size: int = 16,
                 device_name: str = "auto", cache: Path | None = CACHE / "embeddings", encoder=None):
        spec = EMBEDDERS.get(model, {})
        self.model, self.batch_size, self.cache = model, batch_size, cache
        self.query_prefix = spec.get("query", "") if query_prefix is None else query_prefix
        self.passage_prefix = spec.get("passage", "") if passage_prefix is None else passage_prefix
        self.max_seq_length, self.device = max_seq_length, device_name
        self._encode = encoder  # tests: texts -> vectors
        self.revision = revision if encoder else None
        if encoder is None:
            from sentence_transformers import SentenceTransformer

            self.device = device(device_name)
            self._st = SentenceTransformer(model, revision=revision, device=self.device,
                                           trust_remote_code=spec.get("trust_remote_code", False))
            if max_seq_length:
                self._st.max_seq_length = max_seq_length
            self.max_seq_length = self._st.max_seq_length
            self.revision = revision_of(model, revision)
            card = (getattr(self._st, "prompts", None) or {}).get("query")
            if card and card.strip() != self.query_prefix.strip():
                print(f"warning: {model} ships query prompt {card!r}, config uses {self.query_prefix!r}")
            self._encode = lambda texts: self._st.encode(texts, batch_size=batch_size, normalize_embeddings=True,
                                                         convert_to_numpy=True)

    def encode_queries(self, texts: list[str]) -> np.ndarray:
        return np.asarray(self._encode([self.query_prefix + t for t in texts]), dtype=np.float32)

    def encode_passages(self, texts: list[str]) -> np.ndarray:
        texts = [self.passage_prefix + t for t in texts]
        keys = [sha(t) for t in texts]
        folder = self.cache / slug(self.model, self.revision, f"{self.passage_prefix}|{self.max_seq_length}") \
            if self.cache else None
        known: dict[str, np.ndarray] = {}
        if folder and (folder / "keys.json").exists():
            old = np.load(folder / "vectors.npy")
            known = dict(zip(json.loads((folder / "keys.json").read_text()), old))
        todo = sorted({k: t for k, t in zip(keys, texts) if k not in known}.items())
        if todo:
            new = np.asarray(self._encode([t for _, t in todo]), dtype=np.float32)
            known.update(zip([k for k, _ in todo], new))
            if folder:
                folder.mkdir(parents=True, exist_ok=True)
                (folder / "keys.json").write_text(json.dumps(list(known)))
                np.save(folder / "vectors.npy", np.stack(list(known.values())))
                (folder / "meta.json").write_text(json.dumps(
                    {"model": self.model, "revision": self.revision, "passage_prefix": self.passage_prefix,
                     "max_seq_length": self.max_seq_length, "device": self.device}, indent=2))
        return np.stack([known[k] for k in keys])

    def truncated(self, texts: list[str]) -> int | None:
        """How many passages are longer than the model reads (their tail is ignored)."""
        if not hasattr(self, "_st"):
            return None
        tok = self._st.tokenizer
        return sum(len(tok(self.passage_prefix + t)["input_ids"]) > self.max_seq_length for t in texts)


class Reranker:
    """Cross-encoder scores of (query, passage) pairs. Templates wrap the texts for models that need a prompt.
    `onnx_file` runs an ONNX export from the model's repository with onnxruntime on the CPU instead of PyTorch
    (K3: int8 builds such as onnx/model_qint8_arm64.onnx); its scores are raw logits."""

    def __init__(self, model: str, revision: str | None = None, max_length: int = 512, batch_size: int = 16,
                 query_template: str = "{text}", passage_template: str = "{text}", device_name: str = "auto",
                 cache: Path | None = CACHE / "rerank", scorer=None, onnx_file: str | None = None):
        self.model, self.max_length, self.device = model, max_length, device_name
        self.query_template, self.passage_template = query_template, passage_template
        self._score = scorer  # tests: list of (query, passage) -> scores
        self.revision = revision if scorer else None
        self.hits = 0
        if scorer is None and onnx_file:
            import onnxruntime as ort
            from huggingface_hub import hf_hub_download
            from transformers import AutoTokenizer

            self.device = "cpu"
            tok = AutoTokenizer.from_pretrained(model, revision=revision)
            session = ort.InferenceSession(hf_hub_download(model, onnx_file, revision=revision),
                                           providers=["CPUExecutionProvider"])
            self.revision = revision_of(model, revision)
            inputs = {i.name for i in session.get_inputs()}

            def score(pairs):
                out = []
                for i in range(0, len(pairs), batch_size):
                    batch = pairs[i:i + batch_size]
                    enc = tok([a for a, _ in batch], [b for _, b in batch], truncation=True, max_length=max_length,
                              padding=True, return_tensors="np")
                    out.extend(session.run(None, {k: v for k, v in enc.items() if k in inputs})[0][:, 0])
                return out
            self._score = score
        elif scorer is None:
            from sentence_transformers import CrossEncoder

            self.device = device(device_name)
            ce = CrossEncoder(model, revision=revision, max_length=max_length, device=self.device)
            self.revision = revision_of(model, revision)
            self._score = lambda pairs: ce.predict(pairs, batch_size=batch_size, show_progress_bar=False)
        settings = f"{max_length}|{query_template}|{passage_template}" + (f"|{onnx_file}" if onnx_file else "")
        self.path = cache / (slug(model, self.revision, settings) + ".jsonl") if cache else None
        self.known: dict[str, float] = {}
        if self.path and self.path.exists():
            for line in self.path.read_text().splitlines():
                row = json.loads(line)
                self.known[row["k"]] = row["s"]

    def score(self, query: str, passages: list[str]) -> list[float]:
        q = self.query_template.format(text=query)
        pairs = [(q, self.passage_template.format(text=p)) for p in passages]
        keys = [sha(a + "\0" + b) for a, b in pairs]
        todo = [(k, p) for k, p in zip(keys, pairs) if k not in self.known]
        self.hits += len(pairs) - len(todo)
        if todo:
            scores = [float(s) for s in self._score([p for _, p in todo])]
            self.known.update(zip([k for k, _ in todo], scores))
            if self.path:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with self.path.open("a") as f:
                    f.writelines(json.dumps({"k": k, "s": s}) + "\n" for (k, _), s in zip(todo, scores))
        return [self.known[k] for k in keys]


class Seq2Seq:
    """A text-to-text model with a disk cache keyed by the input text: translation (C3), diacritic restoration (Q2).
    Greedy decoding by default, so a rerun without the cache gives the same text."""

    def __init__(self, model: str, revision: str | None = None, max_length: int = 256, batch_size: int = 16,
                 num_beams: int = 1, device_name: str = "auto", cache: Path | None = CACHE / "seq2seq", generator=None):
        self.model, self.max_length, self.device = model, max_length, device_name
        self._generate = generator  # tests: list of texts -> list of texts
        self.revision = revision if generator else None
        if generator is None:
            import torch
            from huggingface_hub import hf_hub_download
            from transformers import (
                AutoModelForSeq2SeqLM,
                AutoTokenizer,
                PreTrainedTokenizerFast,
            )

            self.device = device(device_name)
            try:
                tok = AutoTokenizer.from_pretrained(model, revision=revision)
            except TypeError:  # transformers 5 fails to rebuild some T5 sentencepiece tokenizers: read tokenizer.json
                tok = PreTrainedTokenizerFast(tokenizer_file=hf_hub_download(model, "tokenizer.json", revision=revision),
                                              eos_token="</s>", unk_token="<unk>", pad_token="<pad>")
            net = AutoModelForSeq2SeqLM.from_pretrained(model, revision=revision).to(self.device).eval()
            self.revision = revision_of(model, revision)

            def generate(texts: list[str]) -> list[str]:
                out = [""] * len(texts)
                order = sorted(range(len(texts)), key=lambda i: len(texts[i]))  # batches of similar length
                with torch.inference_mode():
                    for i in range(0, len(order), batch_size):
                        rows = order[i:i + batch_size]
                        enc = tok([texts[j] for j in rows], return_tensors="pt", padding=True, truncation=True,
                                  max_length=max_length).to(self.device)
                        ids = net.generate(**enc, max_length=max_length, num_beams=num_beams, do_sample=False)
                        for j, text in zip(rows, tok.batch_decode(ids, skip_special_tokens=True)):
                            out[j] = text
                return out
            self._generate = generate
        self.path = cache / (slug(model, self.revision, f"{max_length}|{num_beams}") + ".jsonl") if cache else None
        self.known: dict[str, str] = {}
        if self.path and self.path.exists():
            for line in self.path.read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                self.known[row["k"]] = row["t"]

    def generate(self, texts: list[str]) -> list[str]:
        todo = sorted({sha(t): t for t in texts if sha(t) not in self.known}.items())
        if todo:
            new = dict(zip([k for k, _ in todo], self._generate([t for _, t in todo])))
            self.known.update(new)
            if self.path:
                self.path.parent.mkdir(parents=True, exist_ok=True)
                with self.path.open("a", encoding="utf-8") as f:
                    f.writelines(json.dumps({"k": k, "t": t}, ensure_ascii=False) + "\n" for k, t in new.items())
        return [self.known[sha(t)] for t in texts]


SENTENCE = re.compile(r"(?<=[.!?;:])\s+")
# How each translation model marks the languages: a prefix on the input, and one to strip from the output.
TRANSLATORS = {"VietAI/envit5-translation": {"source": "{src}: ", "strip": "{tgt}: "}}


def pieces(line: str, limit: int = 300) -> list[str]:
    """A line cut at sentence ends into pieces of about `limit` characters: translation models read sentences."""
    out: list[str] = []
    for s in SENTENCE.split(line):
        if out and len(out[-1]) + len(s) < limit:
            out[-1] += " " + s
        else:
            out.append(s)
    return out


class Translator(Seq2Seq):
    """C3: Vietnamese <-> English, line by line, so headings, table rows and list items stay apart."""

    def translate(self, texts: list[str], langs: list[str], only: str | None = None) -> list[str]:
        """Each text in the other language; with `only`, texts in any other language get an empty translation."""
        marks = TRANSLATORS.get(self.model, {"source": "", "strip": ""})
        jobs, plan = [], []  # plan: per text, per line, the job indexes of its pieces (None: the line is kept)
        for text, lang in zip(texts, langs):
            src, tgt = ("en", "vi") if lang == "en" else ("vi", "en")
            lines = []
            for line in text.split("\n") if only in (None, lang) else []:
                if not any(c.isalpha() for c in line):
                    lines.append((line, None))
                    continue
                parts = pieces(line.strip())
                lines.append((line, (len(jobs), len(jobs) + len(parts), marks["strip"].format(src=src, tgt=tgt))))
                jobs.extend(marks["source"].format(src=src, tgt=tgt) + p for p in parts)
            plan.append(lines)
        done = self.generate(jobs)
        return ["\n".join(line if span is None else
                          " ".join(d.removeprefix(span[2]).strip() for d in done[span[0]:span[1]])
                          for line, span in lines) for lines in plan]


class Restorer(Seq2Seq):
    """Q2: put the diacritics back on a Vietnamese query typed without them. Only diacritics may change: a word the
    model rewrote, dropped or added is kept as typed, so codes, brands and model numbers survive."""

    def __init__(self, model: str, revision: str | None = None, max_length: int = 128, **kwargs):
        super().__init__(model, revision, max_length, **kwargs)

    def restore(self, text: str) -> str | None:
        """The query with diacritics, or None when it is not Vietnamese typed without diacritics."""
        if not unaccented_vietnamese(text):
            return None
        typed, out = text.split(), self.generate([text])[0].split()
        if len(typed) != len(out):
            return None
        return " ".join(o if fold(o.lower()) == t.lower() else t for t, o in zip(typed, out))


# Chat shorthand with one reading, expanded before the diacritics are restored.
SHORTHAND = {"ko": "không", "k": "không", "khg": "không", "hok": "không", "dc": "được", "đc": "được", "j": "gì",
             "ntn": "như thế nào", "mk": "mình"}


class BigramRestorer:
    """Q2: diacritics from the KB's own wording, with no model. The candidates of a word typed without diacritics
    are the accented forms the chunks contain; a Viterbi pass keeps the sequence with the best bigram score (stupid
    back-off to the word's frequency). A word the KB never uses stays as typed.
    ponytail: counts from one KB version (about 1.3k chunks); back off to a trained model if coverage falls short."""

    model, device = "kb-bigram", "cpu"

    def __init__(self, texts: list[str], revision: str = ""):
        self.revision, self.known = revision, {}
        self.forms: dict[str, Counter] = defaultdict(Counter)  # word without diacritics -> its forms in the KB
        self.pairs: Counter = Counter()
        for text in texts:
            words = WORD.findall(normalize(text))
            for w in words:
                self.forms[fold(w)][w] += 1
            self.pairs.update(pairwise(words))
        self.count = Counter({w: n for forms in self.forms.values() for w, n in forms.items()})
        self.total = sum(self.count.values())

    def step(self, prev: str | None, word: str) -> float:
        if prev is not None and self.pairs[prev, word]:
            return math.log(self.pairs[prev, word] / self.count[prev])
        return math.log(0.4 * (self.count[word] or 0.5) / self.total)

    def restore(self, text: str) -> str | None:
        """The query with diacritics, or None when it is not Vietnamese typed without diacritics."""
        if not unaccented_vietnamese(text):
            return None
        tokens = [SHORTHAND.get(t.lower(), t) for t in text.split()]
        cores = [m.group(0) if (m := WORD.search(t)) else "" for t in tokens]
        shouting = text == text.upper()
        # a short word with a capital after its first letter is a code (dE, OE, SUD): it keeps its letters, but its
        # lowercase form still scores the words around it (the KB is lowercased: "báo sud")
        code = lambda c: not shouting and len(c) <= 4 and c[1:] != c[1:].lower()
        options = [[c.lower()] if code(c) else list(self.forms[c.lower()]) if c.isalpha() and c.lower() in self.forms
                   else [c] for c in cores]
        best = {w: (self.step(None, w), [w]) for w in options[0]}  # Viterbi: best path ending in each candidate
        for words in options[1:]:
            best = {w: max(((s + self.step(p, w), path + [w]) for p, (s, path) in best.items()), key=lambda x: x[0])
                    for w in words}
        path = max(best.values(), key=lambda x: x[0])[1]
        # a word that gains no diacritic stays exactly as typed (LG, FF, block)
        return " ".join(t.replace(c, w, 1) if c and w != c.lower() else t for t, c, w in zip(tokens, cores, path))
