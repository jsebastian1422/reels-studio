import {useCurrentFrame, useVideoConfig} from 'remotion';
import {azar, CX, CY, entre, Lienzo, proyectar} from '../util';
import {Estrellas} from './Estrellas';

const CRATERES = Array.from({length: 26}).map((_, i) => ({
	lon: azar(`lc${i}`) * Math.PI * 2,
	lat: (azar(`ll${i}`) - 0.5) * 2.4,
	tam: entre(`lt${i}`, 14, 60),
	color: '#7d7f86',
}));
const MARES = Array.from({length: 6}).map((_, i) => ({
	lon: azar(`lm${i}`) * Math.PI * 2,
	lat: (azar(`lml${i}`) - 0.4) * 1.4,
	tam: entre(`lmt${i}`, 70, 130),
	color: '#8e9097',
	alargado: 1.4,
	opacidad: 0.7,
}));

export const Luna: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const R = 320;
	const giro = t * 0.18;
	return (
		<Lienzo
			defs={
				<>
					<clipPath id="luna-esfera">
						<circle cx={CX} cy={CY} r={R} />
					</clipPath>
					<radialGradient id="luna-luz" cx="30%" cy="30%" r="85%">
						<stop offset="0%" stopColor="#ffffff" stopOpacity={0.25} />
						<stop offset="60%" stopColor="#000" stopOpacity={0} />
						<stop offset="100%" stopColor="#000" stopOpacity={0.85} />
					</radialGradient>
					<radialGradient id="luna-halo">
						<stop offset="72%" stopColor="#dfe6ff" stopOpacity={0.35} />
						<stop offset="100%" stopColor="#dfe6ff" stopOpacity={0} />
					</radialGradient>
				</>
			}
		>
			<Estrellas cantidad={200} semilla="luna" deriva={2} brillo={0.8} />
			<circle cx={CX} cy={CY} r={R * 1.15} fill="url(#luna-halo)" />
			<g clipPath="url(#luna-esfera)">
				<circle cx={CX} cy={CY} r={R} fill="#b9bbc2" />
				{[...MARES, ...CRATERES].map((d, i) => {
					const p = proyectar(d, giro, R);
					if (!p.visible) return null;
					return (
						<g key={i} opacity={p.opacidad}>
							<ellipse cx={CX + p.x} cy={CY + p.y} rx={p.rx} ry={p.ry} fill={d.color} />
							{i >= MARES.length ? (
								<ellipse cx={CX + p.x + p.rx * 0.15} cy={CY + p.y + p.ry * 0.15} rx={p.rx * 0.75} ry={p.ry * 0.75} fill="#a2a4ab" />
							) : null}
						</g>
					);
				})}
				<circle cx={CX} cy={CY} r={R} fill="url(#luna-luz)" />
			</g>
		</Lienzo>
	);
};
