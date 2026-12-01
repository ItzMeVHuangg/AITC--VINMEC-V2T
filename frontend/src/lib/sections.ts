import type { FieldSpec, OutpatientCatalog, OutpatientSlot } from "../types";

/**
 * The visit shows the three outpatient forms only. Specialty fields from the 53-field extraction catalog are not a
 * separate form and has no row of its own: when the conversation records it, it is shown inside the outpatient field it
 * details (ADR 11). Unmentioned specialty fields are not shown.
 */
export const SPECIALTY_ANCHOR: Record<string, string> = {
  symptoms: "illness_course",
  history: "medical_history",
  medication_safety: "medical_history",
  neuro_exam: "specialty_exam",
  red_flags: "specialty_exam",
  paraclinical: "completed_investigations",
  assessment: "working_diagnosis",
};
/** Per-field exceptions to the group anchor. */
export const FIELD_ANCHOR: Record<string, string> = {
  allergies: "allergy_status",
  current_medications: "home_medications",
  egfr: "completed_investigations",
};
const FALLBACK_ANCHOR = "specialty_exam";
/** Specialty fields the patient directory already answers (ADR 12): shown in the patient header, not on a form. */
export const REGISTRY_COVERED = new Set(["age_years"]);

export interface SectionField {
  name: string;
  slot: OutpatientSlot;
  /** Specialty fields written inside this field when recorded, in catalog order. */
  details: string[];
}

export interface FormSection {
  id: string;
  form: string;
  formLabel: string;
  label: string;
  fields: SectionField[];
}

/**
 * Sections in printed order: form → group → field; each field carries the specialty fields it details. Each form is
 * its own page, so a field shared by two forms (allergies) appears in both; it is one value, reviewed once.
 */
export function formSections(catalog: OutpatientCatalog | null, specialty: Record<string, FieldSpec>): FormSection[] {
  const forms = catalog?.forms ?? [];
  const slotNames = new Set(forms.flatMap((form) => form.groups.flatMap((group) => group.fields.map(({ name }) => name))));
  const attached = new Map<string, string[]>();
  for (const spec of Object.values(specialty)) {
    if (slotNames.has(spec.name)) continue; // same field in both catalogs: the outpatient field shows it
    if (REGISTRY_COVERED.has(spec.name)) continue;
    let anchor = FIELD_ANCHOR[spec.name] ?? SPECIALTY_ANCHOR[spec.group] ?? FALLBACK_ANCHOR;
    if (!slotNames.has(anchor)) anchor = FALLBACK_ANCHOR;
    attached.set(anchor, [...(attached.get(anchor) ?? []), spec.name]);
  }
  const sections: FormSection[] = [];
  for (const form of forms) {
    form.groups.forEach((group, index) => {
      const fields = group.fields.map((slot): SectionField => ({ name: slot.name, slot, details: attached.get(slot.name) ?? [] }));
      if (fields.length) sections.push({ id: `${form.id}-${index}`, form: form.id, formLabel: form.label, label: group.label, fields });
    });
  }
  return sections;
}

/** The form that shows a field, whether as an outpatient field or as a specialty detail inside one. */
export function formOf(sections: FormSection[], name: string): string | null {
  return sections.find(({ fields }) => fields.some((f) => f.name === name || f.details.includes(name)))?.form ?? null;
}
