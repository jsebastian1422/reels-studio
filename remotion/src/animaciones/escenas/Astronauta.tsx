import {useCurrentFrame, useVideoConfig} from 'remotion';
import {CX, CY, Lienzo} from '../util';
import {Estrellas} from './Estrellas';

// Astronauta flotando sobre el horizonte de la Tierra
export const Astronauta: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const giro = Math.sin(t * 0.6) * 12;
	const y = CY + Math.sin(t * 0.9) * 18;
	const brazo = Math.sin(t * 1.3) * 10;
	return (
		<Lienzo
			defs={
				<>
					<radialGradient id="as-tierra" cx="50%" cy="0%" r="100%">
						<stop offset="0%" stopColor="#4f8ff7" />
						<stop offset="60%" stopColor="#123a7a" />
						<stop offset="100%" stopColor="#061633" />
					</radialGradient>
					<linearGradient id="as-visor" x1="0" y1="0" x2="1" y2="1">
						<stop offset="0%" stopColor="#ffd38a" />
						<stop offset="45%" stopColor="#3a2a5e" />
						<stop offset="100%" stopColor="#0d1b3d" />
					</linearGradient>
					<filter id="as-blur">
						<feGaussianBlur stdDeviation="14" />
					</filter>
				</>
			}
		>
			<Estrellas cantidad={200} semilla="as" deriva={4} brillo={0.85} />
			<ellipse cx={CX} cy={2550} rx={1300} ry={900} fill="#7cc4ff" opacity={0.5} filter="url(#as-blur)" />
			<ellipse cx={CX} cy={2560} rx={1280} ry={880} fill="url(#as-tierra)" />
			<path d={`M ${CX + 120} ${y + 60} C ${CX + 380} ${y + 260}, ${CX + 260} ${y + 520}, ${CX + 520} ${y + 760}`} fill="none" stroke="#e9ecef" strokeWidth={6} opacity={0.7} />
			<g transform={`translate(${CX} ${y}) rotate(${giro})`}>
				<rect x={-120} y={-110} width={240} height={250} rx={40} fill="#ced4da" />
				<g transform={`rotate(${-20 + brazo} -110 -40)`}>
					<rect x={-215} y={-70} width={110} height={56} rx={28} fill="#f1f3f5" />
					<circle cx={-215} cy={-42} r={34} fill="#dee2e6" />
				</g>
				<g transform={`rotate(${20 - brazo} 110 -40)`}>
					<rect x={105} y={-70} width={110} height={56} rx={28} fill="#f1f3f5" />
					<circle cx={215} cy={-42} r={34} fill="#dee2e6" />
				</g>
				<rect x={-95} y={150} width={78} height={150} rx={36} fill="#f1f3f5" transform={`rotate(${8 + brazo / 2} -56 150)`} />
				<rect x={17} y={150} width={78} height={150} rx={36} fill="#f1f3f5" transform={`rotate(${-8 - brazo / 2} 56 150)`} />
				<rect x={-105} y={-90} width={210} height={260} rx={60} fill="#f8f9fa" />
				<rect x={-50} y={0} width={100} height={60} rx={10} fill="#adb5bd" />
				<circle cx={-25} cy={30} r={9} fill="#e63946" />
				<circle cx={5} cy={30} r={9} fill="#4cc9f0" />
				<circle cx={0} cy={-170} r={120} fill="#f8f9fa" />
				<ellipse cx={0} cy={-165} rx={88} ry={72} fill="url(#as-visor)" />
				<ellipse cx={-35} cy={-195} rx={26} ry={12} fill="#ffffff" opacity={0.55} transform="rotate(-25 -35 -195)" />
			</g>
		</Lienzo>
	);
};
