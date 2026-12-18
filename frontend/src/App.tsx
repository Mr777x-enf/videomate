import { NarratedVideo } from "./NarratedVideo";
import { useState, useEffect } from "react";
import axios from "axios";
import {
	Clapperboard,
	Sparkles,
	AudioLines,
	Plus,
	Trash2,
	ArrowRight,
	Film,
	RefreshCw,
} from "lucide-react";
// Vercel proxies /api to Render through vercel.json.
const base =
	import.meta.env.PROD && location.hostname.endsWith(".vercel.app")
		? "/api"
		: (
				import.meta.env.VITE_API_BASE_URL ||
				(import.meta.env.PROD ? "/api" : "http://localhost:8000/api")
			).replace(/\/+$/, "");
const localMedia = import.meta.env.DEV && base === "http://localhost:8000/api";
const api = axios.create({ baseURL: base, timeout: 150000 });
type Scene = {
	id: string;
	scene_number: number;
	narration: string;
	visual_prompt: string;
	stock_search_query: string;
	audio_path: string;
	visual_path: string;
	audio_duration: number;
	visual_source_url: string;
	visual_creator: string;
};
type Job = {
	id: string;
	project_id: string;
	status: string;
	current_stage: string;
	completed: number;
	progress: number;
	error_message: string;
};
type Project = {
	id: string;
	title: string;
	topic: string;
	status: string;
	narrator_voice: string;
	scene_count: number;
	orientation: string;
	visual_style: string;
	scenes: Scene[];
	duration: number;
	output_video_path: string;
	job: Job;
};
const defaultVoices = {
	"en-US-GuyNeural": "American - Guy",
	"en-US-AriaNeural": "American - Aria",
	"en-GB-OliverNeural": "British - Oliver",
	"en-GB-HollieNeural": "British - Hollie",
	"en-IN-PrabhatNeural": "Indian - Prabhat",
	"en-IN-NeerjaNeural": "Indian - Neerja",
};
const initial = {
	topic: "",
	scene_count: 3,
	narrator_voice: "en-US-GuyNeural",
	orientation: "portrait",
	visual_style: "Cinematic",
};
export default function App() {
	const [form, F] = useState(initial),
		[voices, V] = useState<Record<string, string>>(defaultVoices),
		[page, P] = useState("Studio"),
		[items, I] = useState<Project[]>([]),
		[p, S] = useState<Project>(),
		[job, J] = useState<Job>(),
		[error, E] = useState(""),
		[busy, B] = useState(false),
		[dirty, D] = useState(false),
		[provider, A] = useState("pollinations");
	const [cinematic, setCinematic] = useState(true);
	useEffect(() => {
		api
			.get("/voices")
			.then(({ data }) => {
				if (
					!data ||
					typeof data !== "object" ||
					Array.isArray(data) ||
					!Object.keys(data).length ||
					!Object.values(data).every((v) => typeof v === "string")
				)
					throw new Error("Invalid voice list");
				V(data);
			})
			.catch(() =>
				E(
					`Showing saved narrator choices. Could not load ${base}/voices. Check the API connection and refresh.`,
				),
			);
	}, []);
	async function act(fn: () => Promise<void>) {
		B(true);
		E("");
		try {
			await fn();
		} catch (e) {
			const msg = axios.isAxiosError(e) ? e.response?.data?.detail : null;
			E(
				typeof msg === "string"
					? msg
					: msg?.[0]?.msg || "Request failed. Check the server and retry.",
			);
		} finally {
			B(false);
			J(undefined);
		}
	}
	function load(x: Project) {
		S(x);
		F({
			...initial,
			topic: x.topic,
			narrator_voice: x.narrator_voice,
			orientation: x.orientation,
			scene_count: x.scene_count,
			visual_style: x.visual_style,
		});
		D(false);
		P("Studio");
	}
	async function watch(j: Job) {
		while (j.status === "running") {
			J(j);
			await new Promise((r) => setTimeout(r, 900));
			j = (await api.get(`/jobs/${j.id}`)).data;
		}
		const x = (await api.get(`/projects/${j.project_id}`)).data;
		if (x.scenes.length) load(x);
		if (j.error_message) E(j.error_message);
	}
	function leave() {
		return !dirty || confirm("Discard unsaved changes?");
	}
	function nav(name: string) {
		if (!leave()) return;
		act(async () => {
			if (name !== "Studio")
				I((await api.get(name === "Gallery" ? "/gallery" : "/projects")).data);
			P(name);
			S(undefined);
			F(initial);
			D(false);
		});
	}
	const path = `/projects/${p?.id}`;
	async function save() {
		if (!p) return;
		load(
			(
				await api.put(`${path}/scenes`, {
					narrator_voice: form.narrator_voice,
					scenes: p.scenes.map(
						({
							scene_number,
							narration,
							visual_prompt,
							stock_search_query,
						}) => ({
							scene_number,
							narration,
							visual_prompt,
							stock_search_query,
						}),
					),
				})
			).data,
		);
	}
	function start(action: string) {
		act(async () => {
			if (dirty) await save();
			await watch(
				(
					await api.post(path + action, null, {
						params: { provider, cinematic },
					})
				).data,
			);
		});
	}
	const replaceStills =
		provider === "pexels" &&
		p?.scenes.some((s) => s.visual_path && !s.visual_path.endsWith(".mp4"));
	const ready =
		p?.scenes.every((s) => s.audio_path && s.visual_path) &&
		!dirty &&
		!replaceStills;
	const voice = (
		<div>
			<strong>Narrator</strong>
			<div className="flex gap-2">
				<select
					aria-label="Narrator"
					value={form.narrator_voice}
					onChange={(e) => {
						F({ ...form, narrator_voice: e.target.value });
						if (p) D(true);
					}}
				>
					{Object.entries(voices).map(([v, n]) => (
						<option key={v} value={v}>
							{n}
						</option>
					))}
				</select>
				<button
					type="button"
					title="Preview narrator"
					onClick={() =>
						act(async () => {
							const url = URL.createObjectURL(
								(
									await api.post(
										"/voices/preview",
										{ narrator_voice: form.narrator_voice },
										{ responseType: "blob" },
									)
								).data,
							);
							const a = new Audio(url);
							a.onended = () => URL.revokeObjectURL(url);
							await a.play();
						})
					}
				>
					<AudioLines />
				</button>
			</div>
		</div>
	);
	return (
		<>
			<header>
				<b>
					<Clapperboard /> ReelCraft <em>AI</em>
				</b>
				<nav>
					{["Studio", "Projects", "Gallery"].map((n) => (
						<button
							type="button"
							key={n}
							disabled={busy}
							className={page === n ? "active" : ""}
							onClick={() => nav(n)}
						>
							{n}
						</button>
					))}
				</nav>
				<button type="button" disabled={busy} onClick={() => nav("Studio")}>
					<Plus /> New project
				</button>
			</header>
			<main>
				{error && <aside role="alert">{error}</aside>}
				{job && (
					<article aria-live="polite">
						{job.current_stage} · {job.progress}% · {job.completed} scenes
						complete
						<progress max="100" value={job.progress} />
					</article>
				)}
				<fieldset disabled={busy}>
					{page !== "Studio" ? (
						<>
							<h1>{page}</h1>
							{!items.length && (
								<article>
									{page === "Gallery"
										? "Approved shorts will appear here after export."
										: "Your saved projects will appear here."}
								</article>
							)}
							{items.map((x) => (
								<article key={x.id}>
									<h2>{x.title}</h2>
									<p>
										{x.topic} · {x.duration?.toFixed(1) || x.status}{" "}
										{x.duration ? "s" : ""}
									</p>
									{page === "Gallery" ? (
										<NarratedVideo
											crossOrigin="anonymous"
											controls
											poster={`${base}/gallery/${x.id}/jpg`}
											src={`${base}/gallery/${x.id}/mp4`}
										>
											<track
												kind="captions"
												srcLang="en"
												label="English"
												src={`${base}/gallery/${x.id}/vtt`}
											/>
										</NarratedVideo>
									) : (
										<div className="flex gap-3">
											<button
												type="button"
												onClick={() =>
													act(async () => {
														const y = (await api.get(`/projects/${x.id}`)).data;
														if (y.status === "running") await watch(y.job);
														else if (y.scenes.length) load(y);
														else {
															nav("Studio");
															F({ ...initial, topic: y.topic });
															E(y.job.error_message);
														}
													})
												}
											>
												Open project
											</button>
											{x.output_video_path && (
												<a href={`${base}/projects/${x.id}/download`}>
													Download
												</a>
											)}
											<button
												type="button"
												title="Delete project"
												onClick={() => {
													if (confirm("Delete project history?"))
														act(async () => {
															await api.delete(`/projects/${x.id}`);
															I(items.filter((i) => i.id !== x.id));
														});
												}}
											>
												<Trash2 />
											</button>
										</div>
									)}
								</article>
							))}
						</>
					) : !p ? (
						<>
							<small>
								<Sparkles /> TEXT TO VIDEO
							</small>
							<h1>
								What’s your <em>story?</em>
							</h1>
							<p>
								Turn an idea into a narrated short. Review every scene before
								rendering.
							</p>
							<article>
								<strong>Describe your video</strong>
								<textarea
									aria-label="Video idea"
									rows={4}
									maxLength={500}
									placeholder="Why do some beaches glow blue at night?"
									value={form.topic}
									onChange={(e) => F({ ...form, topic: e.target.value })}
								/>
								<div className="flex justify-between">
									<button
										type="button"
										onClick={() =>
											F({
												...form,
												topic: [
													"How fireflies communicate",
													"A morning at a tea plantation",
													"Where does rain come from?",
												][Math.floor(Math.random() * 3)],
											})
										}
									>
										<Sparkles /> Suggest an idea
									</button>
									<p>{form.topic.length}/500</p>
								</div>
								<section>
									<div>
										<strong>Scenes</strong>
										<div className="flex gap-2">
											{[3, 4, 5].map((n) => (
												<button
													type="button"
													className={`flex-1 ${n === form.scene_count ? "active" : ""}`}
													key={n}
													onClick={() => F({ ...form, scene_count: n })}
												>
													{n}
												</button>
											))}
										</div>
									</div>
									{voice}
									<label>
										<strong>Orientation</strong>
										<select
											value={form.orientation}
											onChange={(e) =>
												F({ ...form, orientation: e.target.value })
											}
										>
											<option value="portrait">9:16 · Vertical</option>
											<option value="landscape">16:9 · Landscape</option>
										</select>
									</label>
									<label>
										<strong>Visual style</strong>
										<select
											value={form.visual_style}
											onChange={(e) =>
												F({ ...form, visual_style: e.target.value })
											}
										>
											{[
												"Cinematic",
												"Documentary",
												"Watercolor",
												"Retro film",
												"Minimal",
											].map((s) => (
												<option key={s}>{s}</option>
											))}
										</select>
									</label>
								</section>
								<button
									type="button"
									className="primary"
									disabled={form.topic.trim().length < 2}
									onClick={() =>
										act(async () =>
											watch((await api.post("/storyboards", form)).data),
										)
									}
								>
									Generate storyboard <ArrowRight />
								</button>
							</article>
						</>
					) : (
						<>
							<small>
								<Film /> STORYBOARD
							</small>
							<h1>{p.title}</h1>
							{p.output_video_path && !dirty && (
								<article>
									<NarratedVideo
										crossOrigin="anonymous"
										controls
										key={p.output_video_path}
										narration={
											localMedia
												? `${base + path}/narration?v=${p.output_video_path}`
												: undefined
										}
										alternate={
											localMedia
												? `${base + path}/browser-video?v=${p.output_video_path}`
												: undefined
										}
										src={`${base + path}/video?v=${p.output_video_path}`}
									>
										<track
											kind="captions"
											srcLang="en"
											label="English"
											src={`${base + path}/captions?v=${p.output_video_path}`}
										/>
									</NarratedVideo>
									<p>
										{p.duration.toFixed(2)}s ·{" "}
										{p.orientation === "portrait" ? "720 × 1280" : "1280 × 720"}{" "}
										· 24 FPS
									</p>
									<a href={`${base + path}/download`}>Download MP4</a>
								</article>
							)}
							<section>
								{voice}
								<label>
									<strong>Render style</strong>
									<select
										value={cinematic ? "motion" : "plain"}
										onChange={(e) => setCinematic(e.target.value === "motion")}
									>
										<option value="motion">
											Cinematic · Word highlights, effects &amp; music
										</option>
										<option value="plain">Simple · Narration only</option>
									</select>
								</label>
								<label>
									<strong>Visual source</strong>
									<select value={provider} onChange={(e) => A(e.target.value)}>
										<option value="pollinations">
											Pollinations · Motion from AI images
										</option>
										<option value="pexels">Pexels · Stock video</option>
									</select>
								</label>
							</section>
							{p.scenes.map((s, i) => {
								const url = `${base + path}/scenes/${s.id}`;
								return (
									<article key={s.id}>
										<h2>
											Scene {i + 1} ·{" "}
											{(
												(!dirty && s.audio_duration) ||
												s.narration.split(/\s+/).length / 2.5
											).toFixed(1)}
											s
										</h2>
										<p>
											{dirty
												? "Unsaved changes"
												: s.audio_path && s.visual_path
													? "Ready"
													: "Assets pending"}
										</p>
										{s.visual_path &&
											(s.visual_path.endsWith(".mp4") ? (
												<video
													controls
													muted
													src={`${url}/visual?v=${s.visual_path}`}
												/>
											) : (
												<img
													alt={s.visual_prompt}
													src={`${url}/visual?v=${s.visual_path}`}
												/>
											))}
										{s.visual_source_url && (
											<a href={s.visual_source_url}>{s.visual_creator}</a>
										)}
										{(
											[
												"narration",
												"visual_prompt",
												"stock_search_query",
											] as const
										).map((k, j) =>
											provider === "pollinations" && j === 2 ? null : (
												<label key={k}>
													<strong>
														{
															["Narration", "Visual prompt", "Stock keywords"][
																j
															]
														}
													</strong>
													<textarea
														value={s[k]}
														onChange={(e) => {
															D(true);
															S({
																...p,
																scenes: p.scenes.map((t) =>
																	t === s ? { ...s, [k]: e.target.value } : t,
																),
															});
														}}
													/>
												</label>
											),
										)}
										{s.audio_path && !dirty && (
											<div>
												<strong>Scene narration</strong>
												{/* biome-ignore lint/a11y/useMediaCaption: Editable transcript directly precedes this preview. */}
												<audio
													controls
													src={`${url}/audio?v=${s.audio_path}`}
												/>
											</div>
										)}
										<button
											type="button"
											onClick={() => start(`/scenes/${s.id}/regenerate`)}
										>
											<RefreshCw /> Regenerate visual
										</button>
									</article>
								);
							})}
							<button type="button" disabled={!dirty} onClick={() => act(save)}>
								Save changes
							</button>
							<button
								type="button"
								className="primary"
								onClick={() => start(ready ? "/render" : "/assets")}
							>
								{ready
									? p.output_video_path
										? "Render again"
										: "Render MP4"
									: replaceStills
										? "Replace still images with video"
										: provider === "pexels"
											? "Get video clips & voiceover"
											: "Generate images & voiceover"}
							</button>
						</>
					)}
				</fieldset>
			</main>
		</>
	);
}
