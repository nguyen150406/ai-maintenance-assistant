"use client";

import { useEffect, useState } from "react";
import { api, ok, type Schemas, type SlotsPatch } from "@/lib/api";
import { SLOT_LABEL } from "@/lib/labels";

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
  const { category_id, brand_id } = value;

  useEffect(() => {
    ok(api.GET("/catalog/categories")).then((categories) => setC((p) => ({ ...p, categories })), () => {});
  }, []);
  useEffect(() => {
    const query = { category_id };
    Promise.all([
      ok(api.GET("/catalog/brands", { params: { query } })),
      ok(api.GET("/catalog/symptoms", { params: { query } })),
    ]).then(([brands, symptoms]) => setC((p) => ({ ...p, brands, symptoms })), () => {});
  }, [category_id]);
  useEffect(() => {
    const query = { category_id, brand_id };
    Promise.all([
      ok(api.GET("/catalog/models", { params: { query: { ...query, limit: 100 } } })),
      ok(api.GET("/catalog/error-codes", { params: { query } })),
    ]).then(([models, codes]) => setC((p) => ({ ...p, models, codes })), () => {});
  }, [category_id, brand_id]);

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
      <label>
        {SLOT_LABEL.category_id}
        <select
          value={category_id ?? ""}
          onChange={(e) => set({ category_id: e.target.value || undefined, brand_id: undefined, model_id: undefined, error_code_id: undefined, symptom_ids: [] })}
        >
          <option value="">Chưa rõ</option>
          {c.categories.map((x) => (
            <option key={x.category_id} value={x.category_id}>
              {x.name.vi}
            </option>
          ))}
        </select>
      </label>
      <label>
        {SLOT_LABEL.brand_id}
        <select
          value={brand_id ?? ""}
          onChange={(e) => set({ brand_id: e.target.value || undefined, model_id: undefined, error_code_id: undefined })}
        >
          <option value="">Chưa rõ</option>
          {c.brands.map((x) => (
            <option key={x.brand_id} value={x.brand_id}>
              {x.name}
            </option>
          ))}
        </select>
      </label>
      <label>
        {SLOT_LABEL.model_id}
        <select value={value.model_id ?? ""} onChange={(e) => set({ model_id: e.target.value || undefined })}>
          <option value="">Chưa rõ</option>
          {c.models.map((x) => (
            <option key={x.model_id} value={x.model_id}>
              {x.model_code}
            </option>
          ))}
        </select>
      </label>
      <label>
        {SLOT_LABEL.error_code_id}
        <select value={value.error_code_id ?? ""} onChange={(e) => set({ error_code_id: e.target.value || undefined })}>
          <option value="">Không có</option>
          {c.codes.map((x) => (
            <option key={x.error_code_id} value={x.error_code_id}>
              {x.code}: {x.meaning.vi}
            </option>
          ))}
        </select>
      </label>
      {category_id && c.symptoms.length > 0 && (
        <div className="symptoms" role="group" aria-label={SLOT_LABEL.symptom_ids}>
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
        </div>
      )}
    </fieldset>
  );
}
