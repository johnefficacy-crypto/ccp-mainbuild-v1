/**
 * PRACTICE-1 redirects into the Practice page (/app/study/practice).
 *
 *   /app/study/subjects        → /app/study/practice, query kept (?subject=…&topic=…)
 *   /app/study/english-drills  → Practice's English tab
 */
import React from "react";
import { Navigate, useLocation } from "react-router-dom";

import { ENGLISH_TAB_ROUTE } from "../features/study/english-drills/englishSubject";

export const PRACTICE_ROUTE = "/app/study/practice";

export function SubjectsToPractice() {
  const { search } = useLocation();
  return <Navigate to={`${PRACTICE_ROUTE}${search}`} replace />;
}

export function EnglishDrillsToPractice() {
  return <Navigate to={ENGLISH_TAB_ROUTE} replace />;
}
