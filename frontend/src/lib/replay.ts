import type { ReplayReport } from "./types";

export interface ReplayVerdict {
  tone: "good" | "warn" | "bad";
  label: string;
  note?: string;
  compared: number;
}

/**
 * Read a replay report the way a scientist would. The server's "verified"
 * only means something if at least one species was actually compared, so a
 * "verified" with nothing compared is shown as unconfirmed rather than green.
 */
export function interpretReplay(report: ReplayReport): ReplayVerdict {
  const compared = Object.keys(report.species_details ?? {}).length;

  if (report.status === "failed") {
    return { tone: "bad", label: "Replay failed", note: report.error, compared };
  }
  if (report.status === "mismatch") {
    return {
      tone: "bad",
      label: "Outputs differ",
      note: "The replayed run does not match the original within the tolerance.",
      compared,
    };
  }
  if (compared === 0) {
    return {
      tone: "warn",
      label: "Not confirmed",
      note: "The server reported verified, but it compared no species, so nothing was actually checked.",
      compared,
    };
  }
  return {
    tone: "good",
    label: "Verified",
    note: `${compared} species matched within the tolerance.`,
    compared,
  };
}
