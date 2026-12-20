#!/usr/bin/env bash
# MIG-GUARD-1: one home for the migration-number rules.
#
#   scripts/check_migration_numbers.sh tree [DIR]
#       Checks the files in DIR (default app/supabase/migrations) as they
#       stand: fails if two files share a numeric prefix (naming both), or if
#       a number at or after GAP_FLOOR is missing. Run on every push to main,
#       so a duplicate that slips past a stale PR run fails main's own CI.
#
#   scripts/check_migration_numbers.sh pr [BASE_REF]
#       The PR rule (unchanged from the old inline workflow step): migrations
#       added by this branch must continue contiguously from the highest
#       number on BASE_REF (default origin/main); applied migrations may not
#       be deleted or renamed, except to resolve a duplicate number. Then runs
#       tree mode on the working tree, which under `pull_request` is the PR's
#       merge result with the current base.
set -euo pipefail

MIGRATIONS_DIR_DEFAULT="app/supabase/migrations"

# Numbering gaps before this number are history, not mistakes (336 is the
# only one); they are ignored. Any gap from here on fails tree mode.
GAP_FLOOR=349

# Numeric prefix of a migration path, without leading zeros: 001_x.sql -> 1.
# Force base-10: bash would otherwise read 008/009 as (invalid) octal.
num_of() {
  local base
  base=$(basename "$1")
  echo $((10#${base%%_*}))
}

tree_mode() {
  local dir="${1:-$MIGRATIONS_DIR_DEFAULT}"
  if [[ ! -d "$dir" ]]; then
    echo "ERROR: migrations directory not found: $dir"
    return 1
  fi

  local -A first_file=()
  local -a numbers=()
  local failed=0 f n
  while IFS= read -r f; do
    n=$(num_of "$f")
    if [[ -n "${first_file[$n]:-}" ]]; then
      echo "ERROR: migration number $n is used by more than one file:"
      echo "  ${first_file[$n]}"
      echo "  $f"
      failed=1
    else
      first_file[$n]="$f"
      numbers+=("$n")
    fi
  done < <(find "$dir" -maxdepth 1 -type f -name '*.sql' | grep -E '/[0-9]+_[^/]*\.sql$' | sort)

  if [[ ${#numbers[@]} -eq 0 ]]; then
    echo "ERROR: no numbered migrations found in $dir"
    return 1
  fi

  local -a sorted
  mapfile -t sorted < <(printf '%s\n' "${numbers[@]}" | sort -n)
  local prev="" missing
  for n in "${sorted[@]}"; do
    if [[ -n "$prev" ]] && (( n > prev + 1 )); then
      for ((missing = prev + 1; missing < n; missing++)); do
        if (( missing >= GAP_FLOOR )); then
          echo "ERROR: migration number $missing is missing (between ${first_file[$prev]} and ${first_file[$n]})"
          failed=1
        fi
      done
    fi
    prev=$n
  done

  if (( failed )); then
    echo ""
    echo "Migration numbers must be unique, and contiguous from $GAP_FLOOR."
    echo "Two files with one number break supabase start (schema_migrations_pkey)."
    return 1
  fi
  echo "OK: ${#sorted[@]} migrations in $dir, numbers unique, no gap from $GAP_FLOOR to ${sorted[-1]}"
}

pr_mode() {
  local base_ref="${1:-origin/main}"
  local dir="$MIGRATIONS_DIR_DEFAULT"
  local BASE ON_MAIN MAX_ON_MAIN ADDED DELETED RENAMED
  BASE=$(git merge-base "$base_ref" HEAD)

  ON_MAIN=$(git ls-tree -r --name-only "$BASE" -- "$dir/" \
    | grep -E "^$dir/[0-9]+_.*\.sql$" \
    | sed -E 's|.*/([0-9]+)_.*|\1|' | sort -n)
  MAX_ON_MAIN=$(echo "$ON_MAIN" | tail -1)

  ADDED=$(git diff --name-only --diff-filter=A "$BASE"...HEAD -- "$dir/*.sql" \
    | grep -E "^$dir/[0-9]+_.*\.sql$" \
    | sed -E 's|.*/([0-9]+)_.*|\1|' | sort -n || true)
  DELETED=$(git diff --name-only --diff-filter=D "$BASE"...HEAD -- "$dir/*.sql" || true)
  RENAMED=$(git diff --name-only --diff-filter=R "$BASE"...HEAD -- "$dir/*.sql" || true)

  if [[ -n "$DELETED" || -n "$RENAMED" ]]; then
    # Exception: allow renaming a migration whose version number is a
    # duplicate on main (two files share the same number). The rename
    # resolves the Supabase schema_migrations unique-key violation; it
    # is the only valid forward path when a duplicate slips through.
    local ALL_EXEMPT=true f num count
    for f in $DELETED $RENAMED; do
      num=$(echo "$f" | sed -E 's|.*/([0-9]+)_.*|\1|')
      # --name-only with --diff-filter=R emits both the old (source) and
      # new (destination) path. The destination number won't exist on
      # main at all — skip it. Only the source number must be a duplicate.
      if ! grep -qx "$num" <<<"$ON_MAIN"; then
        continue
      fi
      count=$(grep -cx "$num" <<<"$ON_MAIN" || true)
      if [[ "$count" -lt 2 ]]; then
        ALL_EXEMPT=false
        break
      fi
    done
    if [[ "$ALL_EXEMPT" == "false" ]]; then
      echo "ERROR: applied migrations must not be deleted or renamed."
      echo "Deleted: $DELETED"
      echo "Renamed: $RENAMED"
      echo ""
      echo "If you need to undo an applied migration, write a NEW forward"
      echo "migration that reverses the change. Never modify a migration"
      echo "that exists on main."
      return 1
    fi
    echo "OK: rename/delete is a duplicate-version hotfix — exempted."
  fi

  if [[ -z "$ADDED" ]]; then
    echo "OK: no new migrations in this PR"
  else
    local num
    for num in $ADDED; do
      if grep -qx "$num" <<<"$ON_MAIN"; then
        echo "ERROR: migration number $num already exists on main"
        echo "Existing file:"
        git ls-tree -r --name-only "$BASE" -- "$dir/" | grep "/${num}_"
        return 1
      fi
    done

    local EXPECTED=$((10#$MAX_ON_MAIN + 1))
    for num in $ADDED; do
      if (( 10#$num != EXPECTED )); then
        echo "ERROR: expected migration $EXPECTED, got $num"
        echo "Migrations must be contiguous starting from $((10#$MAX_ON_MAIN + 1))"
        return 1
      fi
      EXPECTED=$((EXPECTED + 1))
    done
    echo "OK: $(tr "\n" " " <<<"$ADDED" | sed "s/ *$//") contiguous from $((10#$MAX_ON_MAIN + 1))"
  fi

  # The rule above only sees the main this branch was compared with. Check
  # the tree too, so a number another PR took on main in the meantime fails
  # here instead of on main after the merge.
  tree_mode "$dir"
}

case "${1:-}" in
  tree) shift; tree_mode "$@" ;;
  pr)   shift; pr_mode "$@" ;;
  *)
    echo "usage: $0 tree [DIR] | pr [BASE_REF]" >&2
    exit 2
    ;;
esac
