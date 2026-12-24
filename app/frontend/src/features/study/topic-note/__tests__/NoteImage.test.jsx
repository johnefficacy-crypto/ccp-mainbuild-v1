import React from "react";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { NoteBlock } from "../NoteBlocks";
import { NoteMediaContext, thumbBoxStyle } from "../NoteImage";
import { clearNoteImageCache } from "../useNoteImage";
import { api } from "../../../../lib/api";

jest.mock("../../../../lib/api", () => ({ api: { get: jest.fn() } }));

const TOPIC = "aaaaaaaa-0000-0000-0000-000000000002";
const BLOCK = {
  type: "image",
  key: "konark-wheel",
  alt: "Carved stone wheel on the plinth of the Sun Temple",
  caption: "Twenty-four wheels: the temple is built as the Sun's chariot.",
  credit: "Archaeological Survey of India",
  licence: "GODL-India",
  width: 1280,
  height: 960,
  kind: "photo",
};
const URLS = { thumb_url: "https://s.example/t.webp?sig=1", full_url: "https://s.example/f.webp?sig=1", expires_in: 600 };

function renderBlock(block = BLOCK, media = { topicId: TOPIC, cardCode: "gs1-art-konark" }) {
  return render(
    <NoteMediaContext.Provider value={media}>
      <NoteBlock block={block} />
    </NoteMediaContext.Provider>,
  );
}

describe("topic note image block (NOTES-IMG-1)", () => {
  beforeEach(() => {
    clearNoteImageCache();
    api.get.mockReset();
  });

  test("space is reserved before the image loads, with caption and credit already shown", () => {
    api.get.mockReturnValue(new Promise(() => {}));
    renderBlock();
    const space = screen.getByTestId("note-image-space-konark-wheel");
    expect(space.style.aspectRatio).toBe("1280 / 960");
    expect(space.style.height).toBe("360px");
    expect(space.style.maxHeight).toBe("33vh");
    expect(screen.getByText(BLOCK.caption)).toBeTruthy();
    expect(screen.getByTestId("note-image-credit-konark-wheel").textContent).toBe(
      "Photo: Archaeological Survey of India · GODL-India",
    );
    expect(document.querySelector("img")).toBeNull();
  });

  test("thumbnail: lazy, sized from the block, read through the note's media route", async () => {
    api.get.mockResolvedValue(URLS);
    renderBlock();
    const img = await screen.findByAltText(BLOCK.alt);
    expect(api.get).toHaveBeenCalledWith(`/api/study/topics/${TOPIC}/note/media/gs1-art-konark/konark-wheel`);
    expect(img.getAttribute("src")).toBe(URLS.thumb_url);
    expect(img.getAttribute("loading")).toBe("lazy");
    expect(img.getAttribute("width")).toBe("1280");
    expect(img.getAttribute("height")).toBe("960");
    const button = screen.getByTestId("note-image-open-konark-wheel");
    expect(button.style.height).toBe("360px");
    expect(button.style.maxHeight).toBe("33vh");
    expect(button.style.aspectRatio).toBe("1280 / 960");
    expect(screen.queryByTestId("note-image-space-konark-wheel")).toBeNull();
    expect(screen.getByText(BLOCK.caption)).toBeTruthy();
  });

  test("the thumbnail box never exceeds a third of the screen and never upscales a small image", () => {
    expect(thumbBoxStyle(400, 300)).toMatchObject({ height: "300px", maxHeight: "33vh", maxWidth: "100%" });
    expect(thumbBoxStyle(600, 2400)).toMatchObject({ height: "1920px", maxHeight: "33vh" });
    expect(thumbBoxStyle(undefined, undefined).aspectRatio).toBe("4 / 3");
  });

  test("Enter opens the larger view; Escape closes it and focus returns to the thumbnail", async () => {
    api.get.mockResolvedValue(URLS);
    renderBlock();
    await screen.findByAltText(BLOCK.alt);
    const button = screen.getByTestId("note-image-open-konark-wheel");
    expect(button.tagName).toBe("BUTTON"); // Enter and Space activate it natively
    button.focus();
    fireEvent.click(button); // what Enter dispatches on a focused button

    const dialog = screen.getByRole("dialog");
    expect(dialog.getAttribute("aria-modal")).toBe("true");
    expect(dialog.querySelector("img").getAttribute("src")).toBe(URLS.full_url);
    const closeButton = screen.getByRole("button", { name: "Close" });
    expect(document.activeElement).toBe(closeButton);

    fireEvent.keyDown(closeButton, { key: "Escape" });
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.activeElement).toBe(button);
  });

  test("Close button and backdrop also close the larger view", async () => {
    api.get.mockResolvedValue(URLS);
    renderBlock();
    await screen.findByAltText(BLOCK.alt);
    const button = screen.getByTestId("note-image-open-konark-wheel");
    fireEvent.click(button);
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    fireEvent.click(button);
    fireEvent.click(screen.getByRole("dialog"));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.activeElement).toBe(button);
  });

  test("a failed read shows caption and credit only", async () => {
    api.get.mockRejectedValue(new Error("404"));
    const { container } = renderBlock();
    await waitFor(() => expect(screen.queryByTestId("note-image-space-konark-wheel")).toBeNull());
    expect(container.querySelector("img")).toBeNull();
    expect(container.querySelector("button")).toBeNull();
    expect(screen.getByText(BLOCK.caption)).toBeTruthy();
    expect(screen.getByTestId("note-image-credit-konark-wheel")).toBeTruthy();
  });

  test("a broken image is retried once with fresh URLs, then falls back to caption and credit", async () => {
    api.get.mockResolvedValue(URLS);
    const { container } = renderBlock();
    fireEvent.error(await screen.findByAltText(BLOCK.alt));
    await waitFor(() => expect(api.get).toHaveBeenCalledTimes(2));
    await act(async () => {
      fireEvent.error(await screen.findByAltText(BLOCK.alt));
    });
    expect(container.querySelector("img")).toBeNull();
    expect(screen.getByText(BLOCK.caption)).toBeTruthy();
    expect(api.get).toHaveBeenCalledTimes(2);
  });

  test("a map says so in its credit line; no licence, no separator", async () => {
    api.get.mockResolvedValue(URLS);
    const { licence: _l, ...rest } = BLOCK;
    renderBlock({ ...rest, kind: "map", credit: "Survey of India" });
    expect(screen.getByTestId("note-image-credit-konark-wheel").textContent).toBe("Map: Survey of India");
  });

  test("without a note context nothing is fetched; caption and credit still render", () => {
    const { container } = render(<NoteBlock block={BLOCK} />);
    expect(api.get).not.toHaveBeenCalled();
    expect(container.querySelector("img")).toBeNull();
    expect(screen.getByText(BLOCK.caption)).toBeTruthy();
  });

  test("the same image on one page is read once", async () => {
    api.get.mockResolvedValue(URLS);
    render(
      <NoteMediaContext.Provider value={{ topicId: TOPIC, cardCode: "gs1-art-konark" }}>
        <NoteBlock block={BLOCK} />
        <NoteBlock block={BLOCK} />
      </NoteMediaContext.Provider>,
    );
    await waitFor(() => expect(screen.getAllByAltText(BLOCK.alt)).toHaveLength(2));
    expect(api.get).toHaveBeenCalledTimes(1);
  });
});
