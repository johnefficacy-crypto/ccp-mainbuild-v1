// SUPPORT-1: REACT_APP_SUPPORT_WHATSAPP must be an E.164 number
// ("+919876543210"; spaces and dashes are tolerated). Anything else counts as
// unset, and the Help page shows no WhatsApp button.
export function parseSupportWhatsapp(raw) {
  const compact = String(raw || "").replace(/[\s-]/g, "");
  return /^\+[1-9]\d{7,14}$/.test(compact) ? compact : "";
}
