import { readFileSync } from "fs";
import { join } from "path";

/**
 * LEGAL-1 — the seeded e2e users accept the current Terms / Privacy Policy so
 * the consent sheet (ConsentGate) never covers the flows under test.
 *
 * The version is read from the app's own constant, so bumping LEGAL_VERSION
 * never leaves the e2e users behind.
 */
export function currentLegalVersion(): string {
  const src = readFileSync(join(__dirname, "../../src/features/legal/version.js"), "utf8");
  const match = src.match(/export const LEGAL_VERSION = "([^"]+)"/);
  if (!match) throw new Error("LEGAL_VERSION not found in src/features/legal/version.js");
  return match[1];
}

type ServiceRoleClient = {
  from: (table: string) => {
    upsert: (
      values: Record<string, unknown>,
      options: { onConflict: string },
    ) => PromiseLike<{ error: { message?: string } | null }>;
  };
};

/**
 * Record consent on the user's profile with the service-role client (the only
 * writer migration 349's trigger lets through). Before migration 349 is
 * applied the columns do not exist and the app never shows the sheet, so a
 * missing-column error is not a failure.
 */
export async function ensureConsentRecorded(
  db: ServiceRoleClient,
  user: { id: string; email: string },
): Promise<void> {
  const { error } = await db.from("profiles").upsert(
    {
      id: user.id,
      email: user.email,
      consent_version: currentLegalVersion(),
      consented_at: new Date().toISOString(),
    },
    { onConflict: "id" },
  );
  if (error && !/consent_version|consented_at/.test(error.message || "")) {
    throw new Error(`profiles consent upsert for ${user.email}: ${error.message}`);
  }
}
