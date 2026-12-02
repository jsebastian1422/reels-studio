import {useCurrentFrame, useVideoConfig} from 'remotion';
import {azar, CX, CY, Lienzo} from '../util';
import {Estrellas} from './Estrellas';

// Galaxia espiral de dos brazos con rotación diferencial (el centro gira más rápido)
export const Galaxia: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const N = 1400;
	return (
		<Lienzo
			defs={
				<radialGradient id="gal-nucleo">
					<stop offset="0%" stopColor="#fff6dc" stopOpacity={1} />
					<stop offset="30%" stopColor="#ffd88a" stopOpacity={0.7} />
					<stop offset="100%" stopColor="#7b5cff" stopOpacity={0} />
				</radialGradient>
			}
		>
			<Estrellas cantidad={120} semilla="gal" deriva={2} brillo={0.6} tamMax={1.6} />
			<ellipse cx={CX} cy={CY} rx={560} ry={300} fill="url(#gal-nucleo)" opacity={0.55} />
			<g transform={`rotate(-18 ${CX} ${CY})`}>
				{Array.from({length: N}).map((_, i) => {
					const brazo = i % 2;
					const d = Math.pow(azar(`gd${i}`), 0.7) * 500 + 12;
					const disp = (azar(`gj${i}`) - 0.5) * (0.5 + d / 500);
					const ang = brazo * Math.PI + d * 0.0125 + disp + t * 0.35 * (1.2 - d / 600);
					const x = CX + Math.cos(ang) * d;
					const y = CY + Math.sin(ang) * d * 0.48;
					const mezcla = Math.min(1, d / 420);
					const color = mezcla < 0.35 ? '#ffe9b8' : mezcla < 0.7 ? '#e3d8ff' : '#9ec5ff';
					const r = 1.4 + azar(`gr${i}`) * 3 * (1 - mezcla * 0.4);
					return <circle key={i} cx={x} cy={y} r={r} fill={color} opacity={0.5 + azar(`go${i}`) * 0.5} />;
				})}
			</g>
			<ellipse cx={CX} cy={CY} rx={170} ry={95} fill="url(#gal-nucleo)" />
		</Lienzo>
	);
};
