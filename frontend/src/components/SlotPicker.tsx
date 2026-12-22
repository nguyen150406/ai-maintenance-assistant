"use client";

import { useEffect, useState } from "react";
import { Button, Field, Notice, Select } from "@/components/ui";
import { api, ok, type Schemas, type SlotsPatch } from "@/lib/api";
import { SLOT_LABEL, brandName, categoryName, codeName, modelName } from "@/lib/labels";

type Catalog = {
  categories: Schemas["Category"][];
  brands: Schemas["Brand"][];
  models: Schemas["DeviceModel"][];
  symptoms: Schemas["Symptom"][];
  codes: Schemas["ErrorCode"][];
};
const EMPTY: Catalog = { categories: [], brands: [], models: [], symptoms: [], codes: [] };

/** Device and problem pick-lists from the catalogue (FR-01). Every field is optional. */
export function SlotPicker({ value, onChange }: { value: SlotsPatch; onChange: (v: SlotsPatch) => void }) {
  const [c, setC] = useState<Catalog>(EMPTY);
  const [failed, setFailed] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);
  const { category_id, brand_id } = value;

  /** Adds a part of the catalogue, unless the user has chosen something else in the meantime. */
  const fill = (part: Promise<Partial<Catalog>>) => {
    let live = true;
    part.then((x) => live && setC((p) => ({ ...p, ...x })), (e) => live && setFailed(e.message));
    return () => void (live = false);
  };
  useEffect(() => fill(ok(api.GET("/catalog/categories")).then((categories) => ({ categories }))), [attempt]);
  useEffect(() => {
    const query = { category_id };
    return fill(
      Promise.all([
        ok(api.GET("/catalog/brands", { params: { query } })),
        ok(api.GET("/catalog/symptoms", { params: { query } })),
      ]).then(([brands, symptoms]) => ({ brands, symptoms })),
    );
  }, [category_id, attempt]);
  useEffect(() => {
    const query = { category_id, brand_id };
    return fill(
      Promise.all([
        ok(api.GET("/catalog/models", { params: { query: { ...query, limit: 100 } } })),
        ok(api.GET("/catalog/error-codes", { params: { query } })),
      ]).then(([models, codes]) => ({ models, codes })),
    );
  }, [category_id, brand_id, attempt]);

  const set = (patch: SlotsPatch) => {
    const next: SlotsPatch = { ...value, ...patch };
    for (const k of Object.keys(next) as (keyof SlotsPatch)[]) {
      const v = next[k];
      if (v === undefined || v === "" || (Array.isArray(v) && v.length === 0)) delete next[k];
    }
    onChange(next);
  };
  const symptoms = value.symptom_ids ?? [];

  return (
    <fieldset className="slots">
      <legend className="sr-only">Thiết bị và triệu chứng</legend>
      {failed && (
        <Notice tone="danger" role="alert">
          <p>Chưa tải được danh sách thiết bị. {failed}</p>
          <Button
            onClick={() => {
              setFailed(null);
              setAttempt(attempt + 1);
            }}
          >
            Thử lại
          </Button>
        </Notice>
      )}
      <Field label={SLOT_LABEL.category_id}>
        <Select
          value={category_id ?? ""}
          onChange={(e) => set({ category_id: e.target.value || undefined, brand_id: undefined, model_id: undefined, error_code_id: undefined, symptom_ids: [] })}
        >
          <option value="">Chưa rõ</option>
          {/* what is known stays on show while the lists load, or when they fail */}
          {category_id && !c.categories.some((x) => x.category_id === category_id) && <option value={category_id}>{categoryName(category_id)}</option>}
          {c.categories.map((x) => (
            <option key={x.category_id} value={x.category_id}>
              {x.name.vi}
            </option>
          ))}
        </Select>
      </Field>
      <Field label={SLOT_LABEL.brand_id}>
        <Select
          value={brand_id ?? ""}
          onChange={(e) => set({ brand_id: e.target.value || undefined, model_id: undefined, error_code_id: undefined })}
        >
          <option value="">Chưa rõ</option>
          {brand_id && !c.brands.some((x) => x.brand_id === brand_id) && <option value={brand_id}>{brandName(brand_id)}</option>}
          {c.brands.map((x) => (
            <option key={x.brand_id} value={x.brand_id}>
              {x.name}
            </option>
          ))}
        </Select>
      </Field>
      <Field label={SLOT_LABEL.model_id}>
        <Select value={value.model_id ?? ""} onChange={(e) => set({ model_id: e.target.value || undefined })}>
          <option value="">Chưa rõ</option>
          {value.model_id && !c.models.some((x) => x.model_id === value.model_id) && <option value={value.model_id}>{modelName(value.model_id)}</option>}
          {c.models.map((x) => (
            <option key={x.model_id} value={x.model_id}>
              {x.model_code}
            </option>
          ))}
        </Select>
      </Field>
      <Field label={SLOT_LABEL.error_code_id}>
        <Select value={value.error_code_id ?? ""} onChange={(e) => set({ error_code_id: e.target.value || undefined })}>
          <option value="">Không có</option>
          {/* a code read from the message or a photo can be missing from the catalogue: keep showing it */}
          {value.error_code_id && !c.codes.some((x) => x.error_code_id === value.error_code_id) && <option value={value.error_code_id}>{codeName(value.error_code_id)}</option>}
          {c.codes.map((x) => (
            <option key={x.error_code_id} value={x.error_code_id}>
              {x.code} · {x.meaning.vi}
            </option>
          ))}
        </Select>
      </Field>
      {category_id && c.symptoms.length > 0 && (
        <fieldset className="chips">
          <legend>{SLOT_LABEL.symptom_ids}</legend>
          {c.symptoms.map((x) => (
            <label key={x.symptom_id} className="chip">
              <input
                type="checkbox"
                checked={symptoms.includes(x.symptom_id)}
                disabled={!symptoms.includes(x.symptom_id) && symptoms.length >= 5}
                onChange={(e) =>
                  set({
                    symptom_ids: e.target.checked
                      ? [...symptoms, x.symptom_id]
                      : symptoms.filter((s) => s !== x.symptom_id),
                  })
                }
              />
              {x.label.vi}
            </label>
          ))}
        </fieldset>
      )}
    </fieldset>
  );
}
