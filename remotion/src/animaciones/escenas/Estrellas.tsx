import {interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {ALTO, ANCHO, azar, entre, Lienzo} from '../util';

// Capa de estrellas que titilan y se desplazan (paralaje)
export const Estrellas: React.FC<{cantidad?: number; semilla?: string; deriva?: number; brillo?: number; tamMax?: number}> = ({
	cantidad = 220,
	semilla = 'e',
	deriva = 6,
	brillo = 1,
	tamMax = 2.6,
}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	return (
		<g>
			{Array.from({length: cantidad}).map((_, i) => {
				const x = azar(`${semilla}x${i}`) * ANCHO;
				const y = (azar(`${semilla}y${i}`) * ALTO - t * deriva * (0.5 + azar(`${semilla}v${i}`))) % ALTO;
				const r = 1.1 + Math.pow(azar(`${semilla}r${i}`), 2.5) * tamMax;
				const fase = azar(`${semilla}f${i}`) * Math.PI * 2;
				const tit = 0.55 + 0.45 * Math.sin(t * (1.5 + azar(`${semilla}s${i}`) * 3) + fase);
				return <circle key={i} cx={x} cy={y < 0 ? y + ALTO : y} r={r} fill="#ffffff" opacity={tit * brillo} />;
			})}
		</g>
	);
};

// Estrella fugaz cada `cada` segundos
export const EstrellasFugaces: React.FC<{cada?: number; semilla?: string}> = ({cada = 2.6, semilla = 'ef'}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const n = Math.floor(t / cada);
	const p = (t % cada) / 0.7;
	if (p > 1) return null;
	const x0 = entre(`${semilla}x${n}`, 150, 950);
	const y0 = entre(`${semilla}y${n}`, 150, 700);
	const largo = 260;
	const x = x0 - p * 520;
	const y = y0 + p * 300;
	const op = interpolate(p, [0, 0.15, 0.8, 1], [0, 1, 1, 0]);
	return (
		<g opacity={op}>
			<defs>
				<linearGradient id={`fugaz${n}`} x1="0" y1="0" x2="1" y2="0">
					<stop offset="0%" stopColor="#fff" stopOpacity={1} />
					<stop offset="100%" stopColor="#9ec5ff" stopOpacity={0} />
				</linearGradient>
			</defs>
			<line x1={x} y1={y} x2={x + largo} y2={y - largo * 0.577} stroke={`url(#fugaz${n})`} strokeWidth={4} strokeLinecap="round" />
			<circle cx={x} cy={y} r={4} fill="#fff" />
		</g>
	);
};

export const CieloEstrellado: React.FC = () => (
	<Lienzo>
		<Estrellas cantidad={260} semilla="lejos" deriva={3} brillo={0.7} tamMax={1.6} />
		<Estrellas cantidad={120} semilla="medio" deriva={8} brillo={0.9} tamMax={2.6} />
		<Estrellas cantidad={40} semilla="cerca" deriva={16} tamMax={4} />
		<EstrellasFugaces />
	</Lienzo>
);

export const Nebulosa: React.FC = () => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const nubes = [
		{c: '#7b2ff7', x: 380, y: 820, r: 420},
		{c: '#f72585', x: 720, y: 1080, r: 360},
		{c: '#4361ee', x: 560, y: 640, r: 380},
		{c: '#4cc9f0', x: 300, y: 1250, r: 300},
		{c: '#b5179e', x: 820, y: 700, r: 260},
	];
	return (
		<Lienzo
			defs={
				<>
					<filter id="neb-blur" x="-50%" y="-50%" width="200%" height="200%">
						<feGaussianBlur stdDeviation="70" />
					</filter>
					{nubes.map((n, i) => (
						<radialGradient key={i} id={`neb${i}`}>
							<stop offset="0%" stopColor={n.c} stopOpacity={0.85} />
							<stop offset="100%" stopColor={n.c} stopOpacity={0} />
						</radialGradient>
					))}
				</>
			}
		>
			<g filter="url(#neb-blur)" style={{mixBlendMode: 'screen'}}>
				{nubes.map((n, i) => (
					<ellipse
						key={i}
						cx={n.x + Math.sin(t * 0.4 + i) * 40}
						cy={n.y + Math.cos(t * 0.3 + i * 2) * 50}
						rx={n.r * (1 + 0.08 * Math.sin(t * 0.5 + i))}
						ry={n.r * 0.8}
						fill={`url(#neb${i})`}
					/>
				))}
			</g>
			<Estrellas cantidad={140} semilla="neb" deriva={4} brillo={0.9} />
			<Estrellas cantidad={20} semilla="neb2" deriva={10} tamMax={3.6} />
		</Lienzo>
	);
};
