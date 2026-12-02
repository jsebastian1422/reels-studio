import {useCurrentFrame, useVideoConfig} from 'remotion';
import {azar, CX, CY, Lienzo} from '../util';
import {Estrellas} from './Estrellas';

// Agujero negro con disco de acreción que gira, anillo de fotones y arco de luz curvada por la gravedad
export const AgujeroNegro: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const R = 120;
	const ANILLOS = 16;
	const disco = (mitad: 'atras' | 'delante') => (
		<g clipPath={`url(#an-${mitad})`}>
			{Array.from({length: ANILLOS}).map((_, i) => {
				const rx = R * 1.6 + i * 19;
				const calor = 1 - i / ANILLOS;
				const color = calor > 0.7 ? '#fff4d6' : calor > 0.4 ? '#ffb347' : '#e8590c';
				return (
					<ellipse
						key={i}
						cx={CX}
						cy={CY}
						rx={rx}
						ry={rx * 0.2}
						fill="none"
						stroke={color}
						strokeWidth={9}
						strokeDasharray={`${40 + azar(`and${i}`) * 80} ${20 + azar(`ang${i}`) * 50}`}
						strokeDashoffset={-t * (700 / (1 + i * 0.25))}
						opacity={0.25 + calor * 0.6}
					/>
				);
			})}
		</g>
	);
	return (
		<Lienzo
			defs={
				<>
					<clipPath id="an-atras">
						<rect x={0} y={0} width={1080} height={CY} />
					</clipPath>
					<clipPath id="an-delante">
						<rect x={0} y={CY} width={1080} height={1920} />
					</clipPath>
					<radialGradient id="an-brillo">
						<stop offset="55%" stopColor="#ff9f1c" stopOpacity={0.5} />
						<stop offset="100%" stopColor="#ff9f1c" stopOpacity={0} />
					</radialGradient>
					<filter id="an-blur">
						<feGaussianBlur stdDeviation="5" />
					</filter>
				</>
			}
		>
			<Estrellas cantidad={220} semilla="an" deriva={1} brillo={0.7} />
			<ellipse cx={CX} cy={CY} rx={560} ry={260} fill="url(#an-brillo)" opacity={0.6} />
			<g filter="url(#an-blur)">{disco('atras')}</g>
			{/* luz del disco que pasa por detrás y se curva sobre el agujero */}
			<ellipse cx={CX} cy={CY} rx={R * 1.55} ry={R * 1.45} fill="none" stroke="#ffcf7a" strokeWidth={22} opacity={0.75} filter="url(#an-blur)" />
			<circle cx={CX} cy={CY} r={R * 1.08} fill="none" stroke="#fff1c9" strokeWidth={5} opacity={0.9 + 0.1 * Math.sin(t * 6)} />
			<circle cx={CX} cy={CY} r={R} fill="#000000" />
			<g filter="url(#an-blur)">{disco('delante')}</g>
		</Lienzo>
	);
};
