import type { Speaker } from "../types";

const ROLES: Record<string, Speaker> = {
  bs: "doctor",
  "bác sĩ": "doctor",
  bn: "patient",
  "bệnh nhân": "patient",
  "người nhà": "relative",
};

/** Pasted conversation → turns. "BS:" / "BN:" / "Người nhà:" prefixes become display-only speakers; a line without a
 *  prefix is split into sentences (but "…chỗ... chỗ" stays one turn, like the server's text input). */
export function parseConversation(text: string): { speaker: Speaker; text: string }[] {
  const out: { speaker: Speaker; text: string }[] = [];
  for (const raw of text.split(/\n+/)) {
    const line = raw.trim();
    if (!line || line.startsWith("#")) continue;
    const m = line.match(/^([^:]{1,12}):\s*(.+)$/);
    const role = m ? ROLES[m[1].trim().toLocaleLowerCase("vi")] : undefined;
    const body = role && m ? m[2] : line;
    for (const part of body.split(/(?<=[.!?])(?<!\.\.\.)\s+(?=\S)/)) {
      if (part.trim()) out.push({ speaker: role ?? "", text: part.trim() });
    }
  }
  return out;
}
