# Explaining ReelCraft

**Why validate model output twice?** A schema guides generation. Application validation also checks ordering and the exact count requested. A syntactically valid list can still skip scene two.

**Why a worker pool?** Video encoding is expensive. A bounded pool separates processing from HTTP responses and limits CPU pressure. Each task owns a database session. A durable queue would be the next step for multiple hosts.

**How do you prevent stale media?** Saving compares each field with the previous version. A changed voice affects every scene. A changed sentence affects only its MP3. Either invalidates the final output reference.

**How do you avoid overlapping speech?** Set visual duration from the audio track and fade only the picture. Validate the assembled streams and compare their lengths.

**Why keep files outside PostgreSQL?** The database can query small metadata records while the HTTP server handles media ranges. Backups must include both stores.

**What failed during testing?** Gemini rejected an unsupported schema field. Passing JSON Schema directly fixed the three-scene request. A short landscape fixture also exposed a frame-rate validation issue, addressed by constant-rate final encoding.
