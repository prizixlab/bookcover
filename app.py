from __future__ import annotations

import json
from pathlib import Path
from typing import List

import streamlit as st
from PIL import Image

from coverlab.export import append_session_history, export_payload, slugify, timestamp_now
from coverlab.images import ensure_dir, save_image_bytes, save_reference_images
from coverlab.models import (
    BookMetadata,
    CoverConcept,
    CoverImageResult,
    ExportPayload,
    SessionHistoryRecord,
    ToneSettings,
)
from coverlab.openai_client import OpenAIClient, OpenAIConfig
from coverlab.prompts import build_concept_prompt, build_image_prompt, summarize_tones
from coverlab.typography import apply_typography

OUTPUT_DIR = Path("outputs")


def get_client() -> OpenAIClient:
    text_model = st.session_state.get("text_model", "gpt-4.1")
    image_model = st.session_state.get("image_model", "gpt-image-1")
    config = OpenAIConfig(text_model=text_model, image_model=image_model)
    return OpenAIClient(config)


def init_state() -> None:
    defaults = {
        "concepts": [],
        "favorite_concepts": set(),
        "generated_covers": [],
        "concept_prompt": "",
        "image_prompt": "",
        "negative_prompt": "",
        "reference_paths": [],
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def sidebar_inputs() -> BookMetadata:
    st.sidebar.header("Book Details")
    title = st.sidebar.text_input("Book title", value="")
    subtitle = st.sidebar.text_input("Subtitle (optional)", value="")
    author = st.sidebar.text_input("Author name", value="")

    st.sidebar.header("Market & Genre")
    language = st.sidebar.selectbox(
        "Language/market", ["EN", "DE", "FR", "IT", "ES", "PT"], index=0
    )
    genre = st.sidebar.selectbox(
        "Genre", ["Fantasy", "Sci-Fi", "Thriller", "Business", "Memoir", "Other"], index=0
    )
    custom_genre = st.sidebar.text_input("Custom genre (override)", value="")

    st.sidebar.header("Tone Sliders")
    tones = ToneSettings(
        dark_light=st.sidebar.slider("Dark ↔ Light", 0, 100, 50),
        spicy_clean=st.sidebar.slider("Spicy ↔ Clean", 0, 100, 50),
        minimal_ornate=st.sidebar.slider("Minimal ↔ Ornate", 0, 100, 50),
        modern_classic=st.sidebar.slider("Modern ↔ Classic", 0, 100, 50),
    )

    st.sidebar.header("Trim Size")
    trim_choice = st.sidebar.selectbox("Preset", ["6x9", "5x8", "8.5x11", "Custom"])
    custom_width = None
    custom_height = None
    if trim_choice == "Custom":
        custom_width = st.sidebar.number_input("Width (px)", min_value=256, max_value=2048, value=1024)
        custom_height = st.sidebar.number_input("Height (px)", min_value=256, max_value=2048, value=1536)
        trim_size = f"{custom_width}x{custom_height}px"
    else:
        trim_size = trim_choice

    st.sidebar.header("Keywords")
    keywords = st.sidebar.text_input("Keywords/tropes (comma list)", value="")
    avoid = st.sidebar.text_input("Avoid list (comma list)", value="")

    st.sidebar.header("References & Typography")
    reference_files = st.sidebar.file_uploader(
        "Upload reference images (optional)",
        type=["png", "jpg", "jpeg"],
        accept_multiple_files=True,
    )

    st.sidebar.caption(
        "Reference images are used for inspiration only. Avoid copying specific covers or copyrighted art."
    )

    generate_typography = st.sidebar.checkbox("Generate typography overlay", value=False)
    font_preset = st.sidebar.selectbox("Font preset", ["Serif", "Sans", "Display"])

    st.session_state["generate_typography"] = generate_typography
    st.session_state["font_preset"] = font_preset
    st.session_state["reference_files"] = reference_files

    metadata = BookMetadata(
        title=title,
        subtitle=subtitle or None,
        author=author,
        language=language,
        genre=genre,
        custom_genre=custom_genre or None,
        keywords=[item.strip() for item in keywords.split(",") if item.strip()],
        avoid=[item.strip() for item in avoid.split(",") if item.strip()],
        trim_size=trim_size,
        custom_width_px=custom_width,
        custom_height_px=custom_height,
        tones=tones,
    )
    return metadata


def resolve_size(metadata: BookMetadata) -> str:
    preset_map = {
        "6x9": "1024x1536",
        "5x8": "1024x1638",
        "8.5x11": "1024x1324",
    }
    if metadata.trim_size.endswith("px") and metadata.custom_width_px and metadata.custom_height_px:
        return f"{metadata.custom_width_px}x{metadata.custom_height_px}"
    return preset_map.get(metadata.trim_size, "1024x1536")


def handle_reference_uploads(book_slug: str, timestamp: str) -> List[Path]:
    reference_files = st.session_state.get("reference_files") or []
    if not reference_files:
        return []
    ref_bytes = [file.getvalue() for file in reference_files]
    ref_dir = OUTPUT_DIR / book_slug / timestamp / "references"
    return save_reference_images(ref_bytes, ref_dir)


def main() -> None:
    st.set_page_config(page_title="Book Cover Lab", layout="wide")
    init_state()

    st.title("📚 Book Cover Lab")
    st.write("Local-first tool for generating book cover concepts and images.")

    st.sidebar.header("OpenAI Settings")
    st.sidebar.text_input("Text model", value="gpt-4.1", key="text_model")
    st.sidebar.text_input("Image model", value="gpt-image-1", key="image_model")

    metadata = sidebar_inputs()

    tab_concepts, tab_covers, tab_refine, tab_export = st.tabs(
        ["Concepts", "Covers", "Refine", "Export"]
    )

    with tab_concepts:
        st.subheader("Generate Cover Concepts")
        if st.button("Generate Concepts (10)"):
            try:
                client = get_client()
                concept_prompt = build_concept_prompt(metadata)
                st.session_state["concept_prompt"] = concept_prompt
                response = client.generate_concepts(concept_prompt)
                concepts = [CoverConcept(**item) for item in response.get("concepts", [])]
                st.session_state["concepts"] = concepts
                st.session_state["favorite_concepts"] = set()

                record = SessionHistoryRecord(
                    timestamp=timestamp_now(),
                    event="concepts_generated",
                    payload={"prompt": concept_prompt, "count": len(concepts)},
                )
                append_session_history(OUTPUT_DIR, record)
                st.success(f"Generated {len(concepts)} concepts.")
            except Exception as exc:  # noqa: BLE001
                st.error(str(exc))

        concepts = st.session_state.get("concepts", [])
        if concepts:
            for idx, concept in enumerate(concepts, start=1):
                with st.container(border=True):
                    col1, col2 = st.columns([0.9, 0.1])
                    with col1:
                        st.markdown(f"**{idx}. {concept.title}**")
                        st.write(concept.art_direction)
                        st.write(f"**Color palette:** {concept.color_palette}")
                        st.write(f"**Typography:** {concept.typography}")
                        st.write(
                            f"**Negative constraints:** {', '.join(concept.negative_constraints)}"
                        )
                    with col2:
                        favorite = st.checkbox("⭐", key=f"favorite_{idx}")
                        if favorite:
                            st.session_state["favorite_concepts"].add(concept.title)

    with tab_covers:
        st.subheader("Generate Covers")
        concepts = st.session_state.get("concepts", [])
        if not concepts:
            st.info("Generate concepts first.")
        else:
            concept_titles = [concept.title for concept in concepts]
            selected_title = st.selectbox("Select a concept", concept_titles)
            selected_concept = next(
                concept for concept in concepts if concept.title == selected_title
            )
            count = st.selectbox("Number of covers", [4, 8, 12], index=0)

            if st.button("Generate Covers"):
                try:
                    client = get_client()
                    tone_summary = summarize_tones(metadata)
                    timestamp = timestamp_now()
                    book_slug = slugify(metadata.title or "untitled")
                    reference_paths = handle_reference_uploads(book_slug, timestamp)
                    st.session_state["reference_paths"] = reference_paths
                    reference_note = ""
                    if reference_paths:
                        reference_note = (
                            f"Inspiration references provided ({len(reference_paths)} images). "
                            "Use them for mood, lighting, and texture only; do not copy or imitate exact covers. "
                        )

                    prompt, negative_prompt = build_image_prompt(
                        metadata, selected_concept, tone_summary, reference_note
                    )
                    st.session_state["image_prompt"] = prompt
                    st.session_state["negative_prompt"] = negative_prompt

                    size = resolve_size(metadata)
                    images = client.generate_images(prompt, negative_prompt, size=size, n=count)

                    run_dir = OUTPUT_DIR / book_slug / timestamp
                    ensure_dir(run_dir)

                    results: List[CoverImageResult] = []
                    for idx, image_bytes in enumerate(images, start=1):
                        image_path = run_dir / f"cover_{idx}.png"
                        save_image_bytes(image_bytes, image_path)
                        overlay_path = None
                        if st.session_state.get("generate_typography"):
                            image_obj = Image.open(image_path)
                            overlay = apply_typography(
                                image_obj,
                                metadata.title,
                                metadata.author,
                                st.session_state.get("font_preset", "Serif"),
                            )
                            overlay_path = run_dir / f"cover_{idx}_overlay.png"
                            overlay.save(overlay_path, format="PNG")
                        results.append(
                            CoverImageResult(
                                image_path=image_path,
                                overlay_path=overlay_path,
                                prompt=prompt,
                                negative_prompt=negative_prompt,
                                metadata={"concept": selected_concept.model_dump()},
                            )
                        )

                    st.session_state["generated_covers"] = results

                    record = SessionHistoryRecord(
                        timestamp=timestamp,
                        event="covers_generated",
                        payload={
                            "prompt": prompt,
                            "negative_prompt": negative_prompt,
                            "count": len(results),
                            "output_dir": str(run_dir),
                        },
                    )
                    append_session_history(OUTPUT_DIR, record)
                    st.success(f"Generated {len(results)} covers.")
                except Exception as exc:  # noqa: BLE001
                    st.error(str(exc))

            results = st.session_state.get("generated_covers", [])
            if results:
                cols = st.columns(3)
                for idx, result in enumerate(results):
                    with cols[idx % 3]:
                        st.image(str(result.overlay_path or result.image_path), use_column_width=True)
                        st.download_button(
                            "Download",
                            data=Path(result.overlay_path or result.image_path).read_bytes(),
                            file_name=(
                                Path(result.overlay_path or result.image_path).name
                            ),
                            mime="image/png",
                        )

    with tab_refine:
        st.subheader("Refine a Cover")
        results = st.session_state.get("generated_covers", [])
        if not results:
            st.info("Generate covers first.")
        else:
            options = [str(result.image_path) for result in results]
            selected_path = st.selectbox("Select cover", options)
            instructions = st.text_area(
                "Refinement instructions",
                value="",
                placeholder="More cinematic lighting, remove extra hands, stronger contrast...",
            )
            if st.button("Regenerate Variant"):
                try:
                    client = get_client()
                    base_prompt = st.session_state.get("image_prompt", "")
                    negative_prompt = st.session_state.get("negative_prompt", "")
                    prompt = (
                        f"{base_prompt} Refine: {instructions}"
                        if instructions
                        else base_prompt
                    )
                    size = resolve_size(metadata)
                    images = client.generate_images(prompt, negative_prompt, size=size, n=1)

                    timestamp = timestamp_now()
                    book_slug = slugify(metadata.title or "untitled")
                    run_dir = OUTPUT_DIR / book_slug / timestamp
                    ensure_dir(run_dir)
                    image_path = run_dir / "cover_refined.png"
                    save_image_bytes(images[0], image_path)

                    overlay_path = None
                    if st.session_state.get("generate_typography"):
                        image_obj = Image.open(image_path)
                        overlay = apply_typography(
                            image_obj,
                            metadata.title,
                            metadata.author,
                            st.session_state.get("font_preset", "Serif"),
                        )
                        overlay_path = run_dir / "cover_refined_overlay.png"
                        overlay.save(overlay_path, format="PNG")

                    result = CoverImageResult(
                        image_path=image_path,
                        overlay_path=overlay_path,
                        prompt=prompt,
                        negative_prompt=negative_prompt,
                        metadata={"refine_source": selected_path},
                    )
                    st.session_state["generated_covers"].append(result)

                    record = SessionHistoryRecord(
                        timestamp=timestamp,
                        event="cover_refined",
                        payload={"prompt": prompt, "output": str(image_path)},
                    )
                    append_session_history(OUTPUT_DIR, record)
                    st.success("Refined cover generated.")
                except Exception as exc:  # noqa: BLE001
                    st.error(str(exc))

    with tab_export:
        st.subheader("Export")
        results = st.session_state.get("generated_covers", [])
        if not results:
            st.info("Generate covers first.")
        else:
            options = [str(result.overlay_path or result.image_path) for result in results]
            selected = st.selectbox("Select cover to export", options)
            selected_result = next(
                result
                for result in results
                if str(result.overlay_path or result.image_path) == selected
            )
            if st.button("Export selected cover"):
                timestamp = timestamp_now()
                book_slug = slugify(metadata.title or "untitled")
                concept_data = selected_result.metadata.get("concept")
                concept = (
                    CoverConcept(**concept_data)
                    if isinstance(concept_data, dict)
                    else CoverConcept(
                        title="N/A",
                        art_direction="",
                        color_palette="",
                        typography="",
                        negative_constraints=[],
                    )
                )
                payload = ExportPayload(
                    book_slug=book_slug,
                    timestamp=timestamp,
                    concept=concept,
                    metadata=metadata,
                    prompt=selected_result.prompt,
                    negative_prompt=selected_result.negative_prompt,
                    image_path=selected_result.image_path,
                    overlay_path=selected_result.overlay_path,
                )
                export_dir = export_payload(OUTPUT_DIR, payload)

                record = SessionHistoryRecord(
                    timestamp=timestamp,
                    event="exported",
                    payload={"export_dir": str(export_dir)},
                )
                append_session_history(OUTPUT_DIR, record)
                st.success(f"Exported to {export_dir}")


if __name__ == "__main__":
    main()
