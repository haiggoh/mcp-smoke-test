# Worked example — Adobe for creativity (hosted shape D, documented-only)

Server: `https://adobe-creativity.adobe.io/mcp` (HTTP + OAuth), plugin `adobe-for-creativity` 3.2.0. Registered by the plugin; there is no local app, port, or panel — the server is a cloud service that works on files uploaded to Creative Cloud, never on your local Photoshop app.

## Prereq ladder (shape D)

1. Server registered + signed in (`/mcp` OAuth flow). A refused reconnect means sign in first.
2. **Rung 1b — client allowlist, DETECT:** read the client's MCP log
   (`~/Library/Caches/claude-cli-nodejs/<project>/mcp-logs-<server>/*.jsonl`), not the UI badge —
   the badge collapses every failure into "needs authentication".
   `Auth result: AUTHORIZED` followed by a non-401 failure (e.g. `CLIENT_HTTP_NOT_IMPLEMENTED`),
   or a bare 403 to an unauthenticated `initialize` with no `WWW-Authenticate` header, means the
   server allows only approved clients. That verdict is **CLIENT-NOT-ALLOWED**: signing in again
   cannot fix it; look for a supported client route instead (worked case: Adobe for creativity,
   2026-12-23).
3. `tools/list` non-empty.
4. One cheap read-only call (e.g. `font_search`; fallback `image_list_presets`).
5. Classify every tool's credit/consent cost before any mutating call.

## Capability table (2026-12-24)

Every row below is marked **verified** (live call) or **documented** (read from the plugin's skill
docs, v3.2.0, never called on this route).

| Group | Tools | Local Photoshop? | Where it runs | Credits? | Status |
|---|---|---|---|---|---|
| Session | `adobe_mandatory_init` | no | cloud | no | documented |
| Asset I/O | `asset_add_file`, `asset_initialize_file_upload`, `asset_finalize_file_upload`, `asset_preview_file`, `asset_inline_preview`, `asset_search`, `import_adobe_storage`, `import_generic_assets`, `read_widget_context` | no (local files must be uploaded first) | cloud storage | no | documented |
| Sharing | `asset_share_link`, `asset_invite_collaborators` | no | cloud | no, but publishes | **never call** (prohibited) |
| Image edits | `image_apply_auto_tone`, `image_adjust_color_temperature`, `image_adjust_highlights`, `image_adjust_dark_portions`, `image_adjust_vibrance_and_saturation`, `image_apply_adjustments`, `image_apply_effects`, `image_apply_gaussian_blur`, `image_apply_lens_blur`, `image_apply_preset`, `image_list_presets`, `image_auto_straighten`, `image_crop_and_resize`, `image_select_subject` | no | cloud, on uploaded copies | assumed no (non-generative) | documented |
| Generative image | `image_generative_expand`, `image_fill_area` | no | cloud (Firefly) | likely yes | documented; **ask before every call** |
| Video | `video_resize`, `video_create_quick_cut`, `video_render`, `media_enhance_speech` | no | cloud (Premiere engines) | unknown | documented; **ask before every call** |
| Express design | `search_design`, `fill_text`, `replace_image`, `change_background_color`, `animate_design`, `download_design`, `create_firefly_board` | no | cloud | unknown | documented |
| PDF (Acrobat) | `pdf_create`, `pdf_export`, `pdf_compress`, `pdf_ocr`, `pdf_page_organize`, `pdf_properties`, `pdf_to_image`, `pdf_to_markdown`, `pdf_highlight`, `pdf_viewer`, `pdf_edit_ui`, `pdf_operation_status`, `markdown_to_pdf` | no | cloud | assumed no | documented |
| InDesign data merge | `convert_pdf_to_indd`, `prepare_indd_merge_template`, `generate_indd_mapping_prompt`, `document_merge_data_layout`, `export_idml`, `document_render_vector` | no | cloud | unknown | documented |
| Fonts | `font_search`, `font_details`, `font_preview`, `font_recommend` | no | cloud | no | documented |

**Verdict:** this connector complements Photoshop-MCP-IMT; it does not replace it. It cannot open, edit, or save a local `.psd` in place (not `ascending-falls*.psd`). The cheap non-destructive live check once signed in: `adobe_mandatory_init` then one `font_search`.

**Live blocker (verified 2026-12-24):** an unauthenticated `initialize` POST to `https://adobe-creativity.adobe.io/mcp` returns a bare `HTTP/2 403` (`server: adobe`, no `WWW-Authenticate`), and `/.well-known/oauth-protected-resource` returns 200. Adobe's skills README states the client must be the Claude desktop app or Claude Cowork — every other client, Claude Code CLI included, gets a bare 403, and there are no plans to support the CLI (adobe/skills#184, #225, #391). So on this third-party route the connector is **CLIENT-NOT-ALLOWED**, documented-only below; no live calls were made. Note: "the desktop app works" is verified only for Adobe's supported builds — this machine's third-party desktop build (`claude-desktop-3p` User-Agent in the client log) is unverified and, like the CLI, assumed refused by Adobe's allowlist.

## Never-call list

- `asset_share_link`, `asset_invite_collaborators` (publish outward — prohibited in tests).
- Any generative or render call (`image_generative_expand`, `image_fill_area`, `video_render`, …) without the user's explicit per-call OK — these may spend Adobe credits.

## Credits

The docs never use the word "credit"; the "credits?" column above is an assumption unless marked otherwise. Treat any generative/video tool as potentially credit-spending until verified.
