import React from "react";
import { Navigate, useParams } from "react-router-dom";

// Compatibility redirect (ALERT-1): notifications and alert emails used to link
// to /app/exams/<slug-or-id>, which matched no route. The recruitment detail
// page resolves either a DB id or a slug and shows its own "no longer listed"
// state, so old links land there instead of a 404.
export default function RecruitmentLinkRedirect() {
  const { slug } = useParams();
  return <Navigate to={`/app/eligibility/recruitments/${encodeURIComponent(slug)}`} replace />;
}
