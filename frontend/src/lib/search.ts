/** Lower case, no marks, đ → d: "may giat" finds "Máy giặt". */
const fold = (s: string) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replaceAll("đ", "d");

/** Every word of the query appears in the text, in any order. */
export const matches = (text: string, query: string) => {
  const t = fold(text);
  return fold(query).split(/\s+/).every((w) => t.includes(w));
};
