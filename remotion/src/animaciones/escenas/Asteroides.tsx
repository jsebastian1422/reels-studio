import {useCurrentFrame, useVideoConfig} from 'remotion';
import {ALTO, ANCHO, azar, entre, Lienzo} from '../util';
import {Estrellas} from './Estrellas';

const forma = (semilla: string, r: number) => {
	const n = 11;
	return Array.from({length: n})
		.map((_, i) => {
			const a = (i / n) * Math.PI * 2;
			const d = r * entre(`${semilla}v${i}`, 0.72, 1.08);
			return `${(Math.cos(a) * d).toFixed(1)},${(Math.sin(a) * d).toFixed(1)}`;
		})
		.join(' ');
};

const ROCAS = Array.from({length: 14}).map((_, i) => {
	const prof = azar(`ap${i}`);
	const r = 25 + prof * 150;
	return {
		r,
		prof,
		puntos: forma(`as${i}`, r),
		x0: azar(`ax${i}`) * (ANCHO + 400) - 200,
		y0: azar(`ay${i}`) * (ALTO + 400) - 200,
		vx: -20 - prof * 60,
		vy: 15 + prof * 45,
		rot: entre(`ar${i}`, -25, 25),
		gris: Math.round(80 + prof * 60),
	};
}).sort((a, b) => a.prof - b.prof);

export const Asteroides: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	return (
		<Lienzo
			defs={
				<radialGradient id="ast-luz" cx="30%" cy="30%" r="80%">
					<stop offset="0%" stopColor="#fff" stopOpacity={0.35} />
					<stop offset="100%" stopColor="#000" stopOpacity={0.6} />
				</radialGradient>
			}
		>
			<Estrellas cantidad={200} semilla="ast" deriva={3} brillo={0.8} />
			{ROCAS.map((a, i) => {
				const x = ((a.x0 + a.vx * t) % (ANCHO + 400) + ANCHO + 400) % (ANCHO + 400) - 200;
				const y = ((a.y0 + a.vy * t) % (ALTO + 400) + ALTO + 400) % (ALTO + 400) - 200;
				const c = `rgb(${a.gris},${a.gris - 8},${a.gris - 16})`;
				return (
					<g key={i} transform={`translate(${x} ${y}) rotate(${a.rot * t})`} opacity={0.55 + a.prof * 0.45}>
						<polygon points={a.puntos} fill={c} />
						<circle cx={a.r * 0.25} cy={-a.r * 0.2} r={a.r * 0.18} fill="#000" opacity={0.25} />
						<circle cx={-a.r * 0.3} cy={a.r * 0.25} r={a.r * 0.12} fill="#000" opacity={0.25} />
						<polygon points={a.puntos} fill="url(#ast-luz)" />
					</g>
				);
			})}
		</Lienzo>
	);
};
