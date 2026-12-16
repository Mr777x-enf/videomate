# REST interface

All paths below start with /api. See /docs for interactive schemas.

- GET /health checks SQL connectivity. GET /voices maps voice IDs to labels. POST /voices/preview with {"narrator_voice":"en-US-GuyNeural"} returns audio.
- POST /storyboards accepts {"topic":"How clouds form","scene_count":3,"orientation":"portrait","visual_style":"Cinematic","narrator_voice":"en-US-AriaNeural"}. HTTP 202 contains id, project_id and status. Poll GET /jobs/{id} until done or failed. Read progress, completed, current_stage and error_message.
- GET /projects lists history. GET /projects/{pid} returns project, scenes and latest job. DELETE /projects/{pid} removes database history with 204.
- PUT /projects/{pid}/scenes accepts narrator_voice and scenes. Send the full ordered list with scene_number, narration, visual_prompt and stock_search_query. Omit IDs and media paths.
- POST /projects/{pid}/assets and POST /projects/{pid}/scenes/{sid}/regenerate take a provider query parameter. Default pollinations generates scene JPEGs from visual_prompt and visual_style. Regeneration requests a fresh seed. Set POLLINATIONS_FREE_CREDITS_ONLY=true only after confirming a free account. Provider errors are returned on the job. Explicit pexels queues stock media. Both use the saved scene text.
- GET /projects/{pid}/scenes/{sid}/audio or /visual returns a media file. POST /projects/{pid}/render queues assembly when all assets exist. GET /projects/{pid}/video supports byte ranges. GET /projects/{pid}/captions returns WebVTT. GET /projects/{pid}/download returns an attachment.
- GET /gallery lists sample metadata. GET /gallery/{pid}/{kind} serves mp4, jpg or vtt.

Errors use detail. Check 404 for missing resources, 409 for concurrent or premature actions, 422 for invalid fields and 503 for unavailable dependencies. Background failures appear on the job.
