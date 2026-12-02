import {useCurrentFrame, useVideoConfig} from 'remotion';
import {azar, CX, CY, Detalle, entre, Lienzo, proyectar} from '../util';
import {Estrellas} from './Estrellas';

type Variante = {
	base: string;
	halo: string;
	bandas?: string[];
	detalles: Detalle[];
	nubes?: Detalle[];
	anillos?: boolean;
	casquete?: boolean;
	velocidad: number;
};

const manchas = (semilla: string, n: number, colores: string[], tam: [number, number], lat = 1.2, op = 1): Detalle[] =>
	Array.from({length: n}).map((_, i) => ({
		lon: azar(`${semilla}lon${i}`) * Math.PI * 2,
		lat: (azar(`${semilla}lat${i}`) - 0.5) * lat * 2,
		tam: entre(`${semilla}t${i}`, tam[0], tam[1]),
		color: colores[i % colores.length],
		opacidad: op,
		alargado: entre(`${semilla}a${i}`, 1, 1.8),
	}));

const VARIANTES: Record<string, Variante> = {
	tierra: {
		base: '#1f5fbf', halo: '#5aa9ff', velocidad: 0.35,
		detalles: manchas('tierra', 14, ['#3d9a4f', '#5aa860', '#c9b26b'], [45, 120], 1.0),
		nubes: manchas('nubes', 14, ['#ffffff'], [25, 70], 1.2, 0.5),
	},
	marte: {
		base: '#c1440e', halo: '#ff9d6b', velocidad: 0.3, casquete: true,
		detalles: manchas('marte', 18, ['#8f2f0a', '#e0703a', '#a33a10'], [25, 85], 1.1, 0.8),
	},
	jupiter: {
		base: '#d8b48a', halo: '#f0c99a', velocidad: 0.5,
		bandas: ['#e9d3b0', '#c8925f', '#efe0c4', '#b97a4a', '#e6cba4', '#a8693d', '#efdcbc', '#c49064'],
		detalles: [{lon: 0.5, lat: -0.35, tam: 70, color: '#b5532f', alargado: 1.6}, ...manchas('jup', 8, ['#f5e8d0', '#9c5c34'], [12, 30], 0.9, 0.7)],
	},
	saturno: {
		base: '#e3cf9a', halo: '#f3e2b4', velocidad: 0.45, anillos: true,
		bandas: ['#efe0b8', '#d6bd84', '#f2e6c4', '#c9ad73', '#ecdcb0', '#d9c38e'],
		detalles: manchas('sat', 6, ['#f7edd2'], [15, 35], 0.8, 0.5),
	},
};

export const Planeta: React.FC<{variante: keyof typeof VARIANTES}> = ({variante}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const t = frame / fps;
	const v = VARIANTES[variante];
	const R = v.anillos ? 250 : 320;
	const cy = CY + Math.sin(t * 0.8) * 10;
	const giro = t * v.velocidad;
	const id = `pl-${variante}`;

	const anillos = (mitad: 'atras' | 'delante') => (
		<g transform={`rotate(-14 ${CX} ${cy})`}>
			<defs>
				<clipPath id={`${id}-clip-${mitad}`}>
					<rect x={0} y={mitad === 'atras' ? 0 : cy} width={1080} height={mitad === 'atras' ? cy : 1920} />
				</clipPath>
			</defs>
			<g clipPath={`url(#${id}-clip-${mitad})`}>
				{[
					{rx: 1.75, ancho: 34, color: '#cdb98a', op: 0.85},
					{rx: 2.05, ancho: 22, color: '#e8d9b0', op: 0.75},
					{rx: 2.3, ancho: 14, color: '#b9a477', op: 0.6},
				].map((a, i) => (
					<ellipse key={i} cx={CX} cy={cy} rx={R * a.rx} ry={R * a.rx * 0.24} fill="none" stroke={a.color} strokeWidth={a.ancho} opacity={a.op} />
				))}
			</g>
		</g>
	);

	return (
		<Lienzo
			defs={
				<>
					<clipPath id={`${id}-esfera`}>
						<circle cx={CX} cy={cy} r={R} />
					</clipPath>
					<radialGradient id={`${id}-luz`} cx="32%" cy="30%" r="80%">
						<stop offset="0%" stopColor="#ffffff" stopOpacity={0.28} />
						<stop offset="55%" stopColor="#000000" stopOpacity={0} />
						<stop offset="100%" stopColor="#000000" stopOpacity={0.78} />
					</radialGradient>
					<radialGradient id={`${id}-halo`}>
						<stop offset="70%" stopColor={v.halo} stopOpacity={0.45} />
						<stop offset="100%" stopColor={v.halo} stopOpacity={0} />
					</radialGradient>
				</>
			}
		>
			<Estrellas cantidad={170} semilla={variante} deriva={3} brillo={0.8} />
			{v.anillos ? anillos('atras') : null}
			<circle cx={CX} cy={cy} r={R * 1.12} fill={`url(#${id}-halo)`} />
			<g clipPath={`url(#${id}-esfera)`}>
				<circle cx={CX} cy={cy} r={R} fill={v.base} />
				{v.bandas?.map((c, i) => {
					const alto = (R * 2) / v.bandas!.length;
					const ondula = Math.sin(giro * 2 + i) * 6;
					return <rect key={i} x={CX - R} y={cy - R + i * alto + ondula} width={R * 2} height={alto + 2} fill={c} opacity={0.9} />;
				})}
				{[...v.detalles, ...(v.nubes ?? [])].map((d, i) => {
					const esNube = v.nubes?.includes(d);
					const p = proyectar(d, giro * (esNube ? 1.35 : 1), R);
					if (!p.visible) return null;
					return <ellipse key={i} cx={CX + p.x} cy={cy + p.y} rx={p.rx} ry={p.ry} fill={d.color} opacity={p.opacidad} />;
				})}
				{v.casquete ? <ellipse cx={CX} cy={cy - R * 0.93} rx={R * 0.45} ry={R * 0.16} fill="#f4f1ea" opacity={0.9} /> : null}
				<circle cx={CX} cy={cy} r={R} fill={`url(#${id}-luz)`} />
			</g>
			{v.anillos ? anillos('delante') : null}
		</Lienzo>
	);
};
