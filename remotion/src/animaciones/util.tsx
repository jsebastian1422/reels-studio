import {random} from 'remotion';

// Centro del "sujeto" de cada escena: deja arriba espacio para el título y abajo para los subtítulos
export const ANCHO = 1080;
export const ALTO = 1920;
export const CX = 540;
export const CY = 980;

export const azar = (semilla: string | number) => random(semilla);
export const entre = (semilla: string | number, min: number, max: number) => min + random(semilla) * (max - min);

export type Detalle = {lon: number; lat: number; tam: number; color: string; opacidad?: number; alargado?: number};

// Proyecta un detalle de superficie (mancha, cráter, continente) sobre una esfera que gira
export const proyectar = (d: Detalle, giro: number, radio: number) => {
	const lon = d.lon + giro;
	const visible = Math.cos(lon);
	return {
		x: radio * Math.cos(d.lat) * Math.sin(lon),
		y: -radio * Math.sin(d.lat),
		rx: d.tam * (d.alargado ?? 1) * Math.max(0, visible),
		ry: d.tam * Math.cos(d.lat * 0.6),
		opacidad: (d.opacidad ?? 1) * Math.min(1, Math.max(0, visible) * 3),
		visible: visible > 0,
	};
};

// Fondo del espacio profundo, común a casi todas las escenas
export const EspacioProfundo: React.FC<{arriba?: string; abajo?: string}> = ({arriba = '#03040c', abajo = '#0b1030'}) => (
	<rect x={0} y={0} width={ANCHO} height={ALTO} fill={`url(#espacio-${arriba.slice(1)}-${abajo.slice(1)})`}>
		<title>espacio</title>
	</rect>
);

export const DefsEspacio: React.FC<{arriba?: string; abajo?: string}> = ({arriba = '#03040c', abajo = '#0b1030'}) => (
	<linearGradient id={`espacio-${arriba.slice(1)}-${abajo.slice(1)}`} x1="0" y1="0" x2="0" y2="1">
		<stop offset="0%" stopColor={arriba} />
		<stop offset="100%" stopColor={abajo} />
	</linearGradient>
);

export const Lienzo: React.FC<{children: React.ReactNode; defs?: React.ReactNode; arriba?: string; abajo?: string}> = ({
	children,
	defs,
	arriba,
	abajo,
}) => (
	<svg width={ANCHO} height={ALTO} viewBox={`0 0 ${ANCHO} ${ALTO}`} style={{position: 'absolute', inset: 0}}>
		<defs>
			<DefsEspacio arriba={arriba} abajo={abajo} />
			{defs}
		</defs>
		<EspacioProfundo arriba={arriba} abajo={abajo} />
		{children}
	</svg>
);
