import { useRef, useState, type ComponentProps } from "react";
import { Volume2, Pause } from "lucide-react";

type Props = ComponentProps<"video"> & {
	alternate?: string;
	narration?: string;
};

// The narration is the preview clock. The MP4 keeps its own embedded AAC track.
export function NarratedVideo({
	children,
	alternate,
	narration,
	src,
	...props
}: Props) {
	const picture = useRef<HTMLVideoElement>(null);
	const voice = useRef<HTMLAudioElement>(null);
	const [playing, setPlaying] = useState(false);
	const [error, setError] = useState("");
	const [fallback, setFallback] = useState(false);
	const [embedded, setEmbedded] = useState(false);
	const [captions, setCaptions] = useState(false);
	const separate = Boolean(narration && !embedded);
	function sync(force = false) {
		const v = picture.current,
			a = voice.current;
		if (!v || !a || !v.readyState) return;
		if (force || Math.abs(v.currentTime - a.currentTime) > 0.12)
			v.currentTime = a.currentTime;
		v.playbackRate = a.playbackRate;
	}
	function follow() {
		const v = picture.current,
			a = voice.current;
		if (!a || !v || a.paused) return;
		sync();
		if (v.paused && !v.ended)
			void v.play().catch((e) => {
				if (e.name !== "AbortError")
					setError("The picture could not start. Open the MP4 below.");
			});
	}
	function toggle() {
		const player = separate ? voice.current : picture.current;
		if (!player) return;
		if (!player.paused && !player.muted && player.volume > 0) {
			player.pause();
			return;
		}
		setError("");
		player.muted = false;
		if (player.volume === 0) player.volume = 0.8;
		if (player.ended) player.currentTime = 0;
		void player.play().catch((e) => {
			if (e.name !== "AbortError")
				setError("Press Play on the controls below or open the MP4.");
		});
	}
	function showCaptions(enabled: boolean) {
		const track = picture.current?.textTracks[0];
		if (track) track.mode = enabled ? "showing" : "hidden";
		setCaptions(enabled);
	}
	return (
		<>
			<video
				{...props}
				key={fallback ? "webm" : "mp4"}
				ref={picture}
				src={fallback ? alternate : src}
				playsInline
				muted={separate}
				controls={!separate}
				onClick={separate ? toggle : undefined}
				onLoadedMetadata={() => {
					if (separate) {
						showCaptions(captions);
						sync(true);
						follow();
					}
				}}
				onPlaying={() => {
					if (!separate) setPlaying(true);
				}}
				onPause={() => {
					if (!separate) setPlaying(false);
				}}
				onError={() => {
					if (alternate && !fallback) setFallback(true);
					else setError("Video unavailable. Open the MP4 below.");
				}}
			>
				{children}
			</video>
			<div className="flex justify-center gap-2">
				<button type="button" onClick={toggle}>
					{playing ? <Pause /> : <Volume2 />}
					{playing ? "Pause" : "Play with voice"}
				</button>
				{separate && (
					<button
						type="button"
						aria-pressed={captions}
						onClick={() => showCaptions(!captions)}
					>
						Captions {captions ? "on" : "off"}
					</button>
				)}
			</div>
			{separate && (
				// biome-ignore lint/a11y/useMediaCaption: The synchronized video displays the supplied English caption track.
				<audio
					controls
					crossOrigin="anonymous"
					preload="auto"
					className="w-full"
					aria-label="Narrated video timeline and volume"
					ref={voice}
					src={narration}
					onPlay={() => {
						setPlaying(true);
						follow();
					}}
					onPlaying={follow}
					onTimeUpdate={() => sync()}
					onSeeked={() => {
						sync(true);
						follow();
					}}
					onRateChange={() => sync(true)}
					onWaiting={() => picture.current?.pause()}
					onPause={() => {
						setPlaying(false);
						picture.current?.pause();
					}}
					onEnded={() => {
						setPlaying(false);
						picture.current?.pause();
					}}
					onError={() => {
						setEmbedded(true);
						setPlaying(false);
						setError(
							"Voice preview unavailable. Press Play to use the sound embedded in the MP4.",
						);
					}}
				>
					{children}
				</audio>
			)}
			{error && <p role="alert">{error}</p>}
			<a href={src} target="_blank" rel="noreferrer">
				Open narrated MP4
			</a>
		</>
	);
}
