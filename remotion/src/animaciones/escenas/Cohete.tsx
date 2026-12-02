import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {ALTO, ANCHO, azar, CX, CY, Lienzo} from '../util';

// Cohete en vuelo: estelas de estrellas hacia abajo, llama que parpadea y humo
export const Cohete: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const entrada = spring({frame, fps, config: {damping: 16}});
	const y0 = interpolate(entrada, [0, 1], [ALTO + 300, CY - 40]);
	const temblor = Math.sin(frame * 1.7) * 2.5;
	const x = CX + temblor;
	const llama = 1 + 0.18 * Math.sin(frame * 2.3) + 0.1 * Math.sin(frame * 5.1);
	return (
		<Lienzo
			defs={
				<>
					<linearGradient id="co-llama" x1="0" y1="0" x2="0" y2="1">
						<stop offset="0%" stopColor="#fff6c2" />
						<stop offset="40%" stopColor="#ffb703" />
						<stop offset="100%" stopColor="#f3722c" stopOpacity={0} />
					</linearGradient>
					<linearGradient id="co-cuerpo" x1="0" y1="0" x2="1" y2="0">
						<stop offset="0%" stopColor="#c9ced8" />
						<stop offset="45%" stopColor="#ffffff" />
						<stop offset="100%" stopColor="#9aa1ad" />
					</linearGradient>
					<filter id="co-blur">
						<feGaussianBlur stdDeviation="8" />
					</filter>
				</>
			}
		>
			{Array.from({length: 70}).map((_, i) => {
				const sx = azar(`cs${i}`) * ANCHO;
				const vel = 500 + azar(`cv${i}`) * 900;
				const sy = (azar(`cy${i}`) * ALTO + t * vel) % ALTO;
				return <line key={i} x1={sx} y1={sy} x2={sx} y2={sy - vel * 0.06} stroke="#fff" strokeWidth={1.5 + azar(`cw${i}`) * 1.5} opacity={0.6} strokeLinecap="round" />;
			})}
			{Array.from({length: 18}).map((_, i) => {
				const vida = ((t * 1.4 + i / 18) % 1);
				const dx = (azar(`hx${i}`) - 0.5) * 160 * vida;
				return (
					<circle key={i} cx={x + dx} cy={y0 + 230 + vida * 520} r={30 + vida * 90} fill="#d9dde6" opacity={(1 - vida) * 0.28} filter="url(#co-blur)" />
				);
			})}
			<g transform={`translate(${x} ${y0})`}>
				<ellipse cx={0} cy={200 + 70 * llama} rx={46} ry={110 * llama} fill="url(#co-llama)" filter="url(#co-blur)" />
				<ellipse cx={0} cy={185 + 40 * llama} rx={26} ry={70 * llama} fill="#fffbe0" opacity={0.9} />
				{/* aletas */}
				<path d="M -60 90 L -120 190 L -60 170 Z" fill="#e63946" />
				<path d="M 60 90 L 120 190 L 60 170 Z" fill="#e63946" />
				{/* fuselaje */}
				<path d="M 0 -230 C 70 -160 75 -40 62 175 L -62 175 C -75 -40 -70 -160 0 -230 Z" fill="url(#co-cuerpo)" />
				<path d="M 0 -230 C 40 -190 55 -150 60 -110 L -60 -110 C -55 -150 -40 -190 0 -230 Z" fill="#e63946" />
				<rect x={-62} y={160} width={124} height={22} rx={6} fill="#6c757d" />
				<circle cx={0} cy={-30} r={34} fill="#1d3557" stroke="#adb5bd" strokeWidth={10} />
				<circle cx={-10} cy={-40} r={10} fill="#a8dadc" opacity={0.8} />
				<path d="M -8 175 L -8 120 M 8 175 L 8 120" stroke="#dee2e6" strokeWidth={3} />
			</g>
		</Lienzo>
	);
};
