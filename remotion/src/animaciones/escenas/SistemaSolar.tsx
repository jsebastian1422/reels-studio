import {useCurrentFrame, useVideoConfig} from 'remotion';
import {CX, CY, Lienzo} from '../util';
import {Estrellas} from './Estrellas';

const PLANETAS = [
	{nombre: 'mercurio', rx: 125, r: 13, color: '#b4b0a8', fase: 0.5},
	{nombre: 'venus', rx: 175, r: 20, color: '#e8c27a', fase: 2.1},
	{nombre: 'tierra', rx: 235, r: 22, color: '#4f8ff7', fase: 4.0},
	{nombre: 'marte', rx: 295, r: 17, color: '#d0623b', fase: 1.2},
	{nombre: 'jupiter', rx: 380, r: 44, color: '#d9a66b', fase: 3.3},
	{nombre: 'saturno', rx: 470, r: 36, color: '#e3cf8f', fase: 5.4, anillo: true},
];
const INCLINACION = 0.36;

export const SistemaSolar: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const posiciones = PLANETAS.map((p) => {
		const ang = p.fase + t * 1.6 * Math.pow(125 / p.rx, 1.5);
		return {...p, x: CX + Math.cos(ang) * p.rx, y: CY + Math.sin(ang) * p.rx * INCLINACION, delante: Math.sin(ang) > 0};
	});
	const planeta = (p: (typeof posiciones)[number]) => (
		<g key={p.nombre}>
			{p.anillo ? <ellipse cx={p.x} cy={p.y} rx={p.r * 2} ry={p.r * 0.55} fill="none" stroke="#d8c69a" strokeWidth={4} opacity={0.8} /> : null}
			<circle cx={p.x} cy={p.y} r={p.r} fill={p.color} />
			<circle cx={p.x} cy={p.y} r={p.r} fill="url(#ss-sombra)" />
		</g>
	);
	return (
		<Lienzo
			defs={
				<>
					<radialGradient id="ss-sol">
						<stop offset="0%" stopColor="#fffbe6" />
						<stop offset="45%" stopColor="#ffd34d" />
						<stop offset="100%" stopColor="#ff8a00" />
					</radialGradient>
					<radialGradient id="ss-halo">
						<stop offset="0%" stopColor="#ffb703" stopOpacity={0.55} />
						<stop offset="100%" stopColor="#ffb703" stopOpacity={0} />
					</radialGradient>
					<radialGradient id="ss-sombra" cx="35%" cy="35%" r="75%">
						<stop offset="0%" stopColor="#fff" stopOpacity={0.35} />
						<stop offset="60%" stopColor="#000" stopOpacity={0} />
						<stop offset="100%" stopColor="#000" stopOpacity={0.65} />
					</radialGradient>
				</>
			}
		>
			<Estrellas cantidad={180} semilla="ss" deriva={2} brillo={0.75} />
			{PLANETAS.map((p) => (
				<ellipse key={p.nombre} cx={CX} cy={CY} rx={p.rx} ry={p.rx * INCLINACION} fill="none" stroke="#ffffff" strokeOpacity={0.14} strokeWidth={2} />
			))}
			{posiciones.filter((p) => !p.delante).map(planeta)}
			<circle cx={CX} cy={CY} r={170 + 8 * Math.sin(t * 2)} fill="url(#ss-halo)" />
			<circle cx={CX} cy={CY} r={78} fill="url(#ss-sol)" />
			{posiciones.filter((p) => p.delante).map(planeta)}
		</Lienzo>
	);
};
