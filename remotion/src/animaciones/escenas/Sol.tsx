import {interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {azar, CX, CY, entre, Lienzo} from '../util';
import {Estrellas} from './Estrellas';

// Sol con granulación que parpadea, corona que gira y una protuberancia que crece
export const Sol: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const R = 290;
	const RAYOS = 36;
	const arco = interpolate(t % 4, [0, 2, 4], [0, 1, 0]);
	return (
		<Lienzo
			arriba="#0a0300"
			abajo="#1a0800"
			defs={
				<>
					<radialGradient id="sol-cuerpo" cx="45%" cy="42%">
						<stop offset="0%" stopColor="#fff8d6" />
						<stop offset="40%" stopColor="#ffd23f" />
						<stop offset="80%" stopColor="#ff8c1a" />
						<stop offset="100%" stopColor="#e85d04" />
					</radialGradient>
					<radialGradient id="sol-halo">
						<stop offset="40%" stopColor="#ffb703" stopOpacity={0.6} />
						<stop offset="100%" stopColor="#ff6d00" stopOpacity={0} />
					</radialGradient>
					<clipPath id="sol-esfera">
						<circle cx={CX} cy={CY} r={R} />
					</clipPath>
					<filter id="sol-blur">
						<feGaussianBlur stdDeviation="6" />
					</filter>
				</>
			}
		>
			<Estrellas cantidad={90} semilla="sol" deriva={2} brillo={0.5} tamMax={1.4} />
			<circle cx={CX} cy={CY} r={R * 2.1 + Math.sin(t * 2) * 15} fill="url(#sol-halo)" />
			<g transform={`rotate(${t * 6} ${CX} ${CY})`} filter="url(#sol-blur)">
				{Array.from({length: RAYOS}).map((_, i) => {
					const a = (i / RAYOS) * Math.PI * 2;
					const largo = R * (1.25 + 0.25 * Math.sin(t * 3 + i * 1.7) + azar(`ray${i}`) * 0.2);
					const ancho = 0.06;
					const p = (ang: number, r: number) => `${CX + Math.cos(ang) * r},${CY + Math.sin(ang) * r}`;
					return <polygon key={i} points={`${p(a - ancho, R * 0.95)} ${p(a, largo)} ${p(a + ancho, R * 0.95)}`} fill="#ffb703" opacity={0.55} />;
				})}
			</g>
			<path
				d={`M ${CX + R * 0.55} ${CY - R * 0.83} Q ${CX + R * 1.05} ${CY - R * (1.1 + arco * 0.5)} ${CX + R * 0.92} ${CY - R * 0.38}`}
				fill="none"
				stroke="#ff7b00"
				strokeWidth={18}
				strokeLinecap="round"
				opacity={0.85 * arco}
				filter="url(#sol-blur)"
			/>
			<circle cx={CX} cy={CY} r={R} fill="url(#sol-cuerpo)" />
			<g clipPath="url(#sol-esfera)">
				{Array.from({length: 140}).map((_, i) => {
					const ang = azar(`ga${i}`) * Math.PI * 2;
					const d = Math.sqrt(azar(`gd${i}`)) * R;
					return (
						<circle
							key={i}
							cx={CX + Math.cos(ang) * d}
							cy={CY + Math.sin(ang) * d}
							r={entre(`gr${i}`, 8, 22)}
							fill="#fff3b0"
							opacity={0.12 + 0.12 * Math.sin(t * 4 + i)}
						/>
					);
				})}
			</g>
		</Lienzo>
	);
};
