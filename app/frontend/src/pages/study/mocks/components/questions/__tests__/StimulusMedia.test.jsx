import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";

import QuestionStimuli from "../shared/QuestionStimuli";
import StimulusPanel from "../../../../../../features/study/practice/StimulusPanel";
import { api } from "../../../../../../lib/api";
import { clearStimulusMediaCache } from "../../../../../../lib/hooks/useStimulusMedia";

jest.mock("../../../../../../lib/api", () => ({ api: { get: jest.fn() } }));

const ALT = "Bar chart of exports by year, 2019 to 2023.";
const chart = { id: "s-chart", stimulus_type: "chart", display_order: 1, media: { ref: "s-chart", alt_text: ALT, kind: "chart" } };
const MEDIA_PATH = "/api/study/mocks/attempts/att-1/stimuli/s-chart/media";

const signed = (url = "https://storage.test/one.png") => ({ url, expires_in: 300, alt_text: ALT });

beforeEach(() => {
  api.get.mockReset();
  clearStimulusMediaCache();
});

test("a media stimulus renders its image with the alt text", async () => {
  api.get.mockResolvedValue(signed());
  render(<QuestionStimuli stimuli={[chart]} attemptId="att-1" />);
  expect(screen.getByRole("status")).toHaveTextContent("Loading image");
  const img = await screen.findByTestId("question-stimulus-media-0");
  expect(img).toHaveAttribute("src", "https://storage.test/one.png");
  expect(img).toHaveAttribute("alt", ALT);
  expect(api.get).toHaveBeenCalledTimes(1);
  expect(api.get).toHaveBeenCalledWith(MEDIA_PATH);
});

test("the attempt id falls back to the route", async () => {
  api.get.mockResolvedValue(signed());
  render(
    <MemoryRouter initialEntries={["/app/study/mocks/attempts/att-1/review"]}>
      <Routes>
        <Route path="/app/study/mocks/attempts/:attemptId/review" element={<QuestionStimuli stimuli={[chart]} />} />
      </Routes>
    </MemoryRouter>,
  );
  await screen.findByTestId("question-stimulus-media-0");
  expect(api.get).toHaveBeenCalledWith(MEDIA_PATH);
});

test("the signed url is cached for the same attempt and ref", async () => {
  api.get.mockResolvedValue(signed());
  const first = render(<QuestionStimuli stimuli={[chart]} attemptId="att-1" />);
  await screen.findByTestId("question-stimulus-media-0");
  first.unmount();
  render(<QuestionStimuli stimuli={[chart]} attemptId="att-1" />);
  await screen.findByTestId("question-stimulus-media-0");
  expect(api.get).toHaveBeenCalledTimes(1);
});

test("a load failure re-fetches once, then shows the alt text", async () => {
  api.get.mockResolvedValueOnce(signed()).mockResolvedValueOnce(signed("https://storage.test/two.png"));
  render(<QuestionStimuli stimuli={[chart]} attemptId="att-1" />);
  fireEvent.error(await screen.findByTestId("question-stimulus-media-0"));
  await waitFor(() =>
    expect(screen.getByTestId("question-stimulus-media-0")).toHaveAttribute("src", "https://storage.test/two.png"),
  );
  expect(api.get).toHaveBeenCalledTimes(2);

  fireEvent.error(screen.getByTestId("question-stimulus-media-0"));
  const fallback = await screen.findByTestId("question-stimulus-media-fallback-0");
  expect(fallback).toHaveTextContent(ALT);
  expect(fallback).toHaveAttribute("aria-label", ALT);
  expect(screen.queryByTestId("question-stimulus-media-0")).toBeNull();
  expect(api.get).toHaveBeenCalledTimes(2);
});

test("a refused url shows the alt text", async () => {
  api.get.mockRejectedValue(Object.assign(new Error("Media not found"), { status: 404 }));
  render(<QuestionStimuli stimuli={[chart]} attemptId="att-1" />);
  expect(await screen.findByTestId("question-stimulus-media-fallback-0")).toHaveTextContent(ALT);
  expect(api.get).toHaveBeenCalledTimes(1);
});

test("a media stimulus without a ref or attempt shows its alt text and fetches nothing", () => {
  const { unmount } = render(<QuestionStimuli stimuli={[{ id: "m", stimulus_type: "image", alt_text: "A map" }]} attemptId="att-1" />);
  expect(screen.getByTestId("question-stimulus-media-fallback-0")).toHaveTextContent("A map");
  unmount();
  render(<QuestionStimuli stimuli={[chart]} />);
  expect(screen.getByTestId("question-stimulus-media-fallback-0")).toHaveTextContent(ALT);
  expect(api.get).not.toHaveBeenCalled();
});

test("tapping the image opens it at full size; Escape closes it", async () => {
  api.get.mockResolvedValue(signed());
  render(<QuestionStimuli stimuli={[chart]} attemptId="att-1" />);
  await screen.findByTestId("question-stimulus-media-0");
  fireEvent.click(screen.getByRole("button", { name: ALT }));
  const dialog = screen.getByRole("dialog", { name: ALT });
  expect(dialog.querySelector("img")).toHaveAttribute("alt", ALT);
  expect(screen.getByRole("button", { name: "Close" })).toHaveFocus();
  fireEvent.keyDown(document, { key: "Escape" });
  expect(screen.queryByRole("dialog")).toBeNull();
});

test("the practice stimulus panel renders media for its attempt", async () => {
  api.get.mockResolvedValue(signed());
  render(<StimulusPanel stimuli={[chart]} caption="Chart" attemptId="att-1" />);
  expect(await screen.findByTestId("question-stimulus-media-0")).toHaveAttribute("alt", ALT);
  expect(api.get).toHaveBeenCalledWith(MEDIA_PATH);
});

test("text stimuli render as before and fetch nothing", () => {
  const stimuli = [
    { id: "p1", stimulus_type: "passage", content_text: "Read the following passage.", display_order: 1 },
    { id: "t1", stimulus_type: "table", content_text: "Year | Exports", display_order: 2 },
  ];
  const { container } = render(<QuestionStimuli stimuli={stimuli} attemptId="att-1" />);
  expect(api.get).not.toHaveBeenCalled();
  expect(container.firstChild).toMatchSnapshot();
});
