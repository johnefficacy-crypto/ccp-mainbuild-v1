import React from "react";
import PropTypes from "prop-types";
import TaskCard from "./TaskCard";

/**
 * One day of the board.
 *
 * The WHOLE column is a drop target, and the gaps between cards are the
 * precise ones inside it. That split matters: native drag-and-drop refuses a
 * drop on any element whose `dragover` handler does not call
 * `preventDefault()`, so when only the 8px gaps handled it, the rest of a
 * column — the space under the last card, an empty column's body, the surface
 * of a card — silently rejected every drop and the card sprang back. Dropping
 * on the column means "this day, at the end"; dropping on a gap means "this
 * day, exactly here".
 */
export default function DayColumn({
  day,
  isToday,
  grabbedId,
  grabbedPlacement,
  onGrabToggle,
  onCardKeyDown,
  onRemove,
  onOpen,
  onAddTopic,
  canAdd = true,
  onDragStart,
  onDragEnd,
  onDropAt,
  busy,
  maxTasks,
}) {
  const tasks = day.tasks || [];
  const over = maxTasks != null && tasks.length > maxTasks;

  function gap(index) {
    const ghost =
      grabbedPlacement &&
      grabbedPlacement.date === day.date &&
      grabbedPlacement.index === index;
    return (
      <li
        key={`gap-${index}`}
        data-testid="board-drop-gap"
        data-date={day.date}
        data-index={index}
        onDragOver={(e) => {
          e.preventDefault();
          e.dataTransfer.dropEffect = "move";
        }}
        onDrop={(e) => {
          e.preventDefault();
          // The column below is a drop target too. Without this the same drop
          // would commit twice: once here at the dropped position, once there
          // at the end of the day.
          e.stopPropagation();
          const id = e.dataTransfer.getData("text/plain");
          if (id) onDropAt?.(id, day.date, index);
        }}
        className={`h-2 rounded ${ghost ? "bg-[#2E2218]" : "bg-transparent"}`}
      />
    );
  }

  return (
    <section
      aria-label={`${day.label}, ${tasks.length} ${tasks.length === 1 ? "task" : "tasks"}`}
      onDragOver={(e) => {
        // Accepts the drag anywhere in the column, including over a card:
        // `dragover` bubbles, so a card the pointer is over is covered by
        // this one handler rather than by a handler of its own.
        e.preventDefault();
        e.dataTransfer.dropEffect = "move";
      }}
      onDrop={(e) => {
        e.preventDefault();
        const id = e.dataTransfer.getData("text/plain");
        // No index: the column knows the day, not the position. A drop that
        // wanted a position landed on a gap and stopped there.
        if (id) onDropAt?.(id, day.date, tasks.length);
      }}
      className={`flex min-w-[210px] flex-1 flex-col rounded-xl border p-3 ${
        isToday ? "border-[#2E2218] bg-[#FBF6EF]" : "border-[#E7DECB] bg-white/60"
      }`}
    >
      <header className="mb-2">
        <h3 className="font-heading text-[14px] leading-tight text-[#2E2218]">
          {day.label}
        </h3>
        <p className="num-mono text-[10.5px] text-clay-700">
          {tasks.length} {tasks.length === 1 ? "block" : "blocks"}
          {maxTasks != null ? ` of ${maxTasks}` : ""}
        </p>
        {over && (
          <p className="mt-1 text-[10.5px] text-amber-700">
            Over your daily limit of {maxTasks}.
          </p>
        )}
      </header>

      <ul className="flex flex-col gap-0">
        {gap(0)}
        {tasks.map((task, i) => (
          <React.Fragment key={task.id}>
            <TaskCard
              task={task}
              grabbed={grabbedId === task.id}
              onGrabToggle={onGrabToggle}
              onKeyDown={onCardKeyDown}
              onRemove={onRemove}
              onOpen={onOpen}
              onDragStart={onDragStart}
              onDragEnd={onDragEnd}
              busy={busy}
            />
            {gap(i + 1)}
          </React.Fragment>
        ))}
      </ul>

      {tasks.length === 0 && (
        <p className="py-3 text-[11.5px] text-clay-700">
          Nothing here yet. Add a topic, or drag a block in from another day.
        </p>
      )}

      {onAddTopic && (
        // PLAN-PICK-1: the picker opens for THIS day. Switched off — not
        // hidden — when there is no plan to add to (PLAN-GUARD-1).
        <button
          type="button"
          data-testid="day-add-topic"
          aria-haspopup="dialog"
          aria-label={`Add a topic to ${day.label}`}
          disabled={!canAdd}
          onClick={() => onAddTopic(day)}
          className="mt-auto rounded-lg border border-dashed border-[#2E2218]/50 px-2 py-1.5 text-[12px] font-semibold text-[#2E2218] hover:bg-[#F3EADB] focus:outline-none focus-visible:ring-2 focus-visible:ring-[#2E2218] disabled:cursor-not-allowed disabled:opacity-50"
        >
          + Add topic
        </button>
      )}
    </section>
  );
}

DayColumn.propTypes = {
  day: PropTypes.shape({
    date: PropTypes.string.isRequired,
    label: PropTypes.string.isRequired,
    tasks: PropTypes.array,
  }).isRequired,
  isToday: PropTypes.bool,
  grabbedId: PropTypes.string,
  grabbedPlacement: PropTypes.shape({
    date: PropTypes.string,
    index: PropTypes.number,
  }),
  onGrabToggle: PropTypes.func,
  onCardKeyDown: PropTypes.func,
  onRemove: PropTypes.func,
  onOpen: PropTypes.func,
  /** Opens the topic picker for this day. */
  onAddTopic: PropTypes.func,
  /** False when nothing can be added (no active plan). */
  canAdd: PropTypes.bool,
  onDragStart: PropTypes.func,
  onDragEnd: PropTypes.func,
  onDropAt: PropTypes.func,
  busy: PropTypes.bool,
  maxTasks: PropTypes.number,
};
