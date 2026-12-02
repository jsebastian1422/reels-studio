import {useMemo} from 'react';
import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {Estilo, Palabra, ZonaSegura} from '../tipos';

const MAX_PALABRAS = 3;
const MAX_CARACTERES = 18;
const ALTO_BLOQUE = 260; // debe coincidir con SUB_ALTO_PX de core/revisar.py
const CENTRO = 0.66; // centro vertical del bloque (fracción del alto), dentro de la zona segura

type Grupo = {palabras: Palabra[]; inicio: number; fin: number};

// Agrupa palabras en bloques cortos, cortando en puntuación
export const agrupar = (palabras: Palabra[]): Grupo[] => {
	const grupos: Grupo[] = [];
	let actual: Palabra[] = [];
	const cerrar = () => {
		if (actual.length) grupos.push({palabras: actual, inicio: actual[0].inicio, fin: actual[actual.length - 1].fin});
		actual = [];
	};
	for (const p of palabras) {
		const largo = [...actual, p].map((w) => w.palabra).join(' ').length;
		if (actual.length >= MAX_PALABRAS || (actual.length > 0 && largo > MAX_CARACTERES)) cerrar();
		actual.push(p);
		if (/[.,!?;:…]$/.test(p.palabra)) cerrar();
	}
	cerrar();
	// Cada grupo se sostiene hasta que empieza el siguiente (máx. 0,5 s extra)
	return grupos.map((g, i) => ({...g, fin: Math.min(grupos[i + 1]?.inicio ?? g.fin + 0.5, g.fin + 0.5)}));
};

export const Subtitulos: React.FC<{palabras: Palabra[]; estilo: Estilo; zona: ZonaSegura; serif?: boolean}> = ({
	palabras,
	estilo,
	zona,
	serif = false,
}) => {
	const frame = useCurrentFrame();
	const {fps, height, width} = useVideoConfig();
	const t = frame / fps;
	const grupos = useMemo(() => agrupar(palabras), [palabras]);
	const grupo = grupos.find((g) => t >= g.inicio && t < g.fin);
	if (!grupo) return null;
	const entrada = interpolate(t - grupo.inicio, [0, 0.12], [0.85, 1], {extrapolateRight: 'clamp'});
	const limpiar = (s: string) => s.replace(/[.,;:]$/, '');

	return (
		<AbsoluteFill style={{pointerEvents: 'none'}}>
			<div
				style={{
					position: 'absolute',
					top: height * CENTRO - ALTO_BLOQUE / 2,
					left: zona.lados,
					width: width - zona.lados * 2,
					height: ALTO_BLOQUE,
					display: 'flex',
					alignItems: 'center',
					justifyContent: 'center',
					flexWrap: 'wrap',
					gap: '0 30px',
					transform: `scale(${entrada})`,
					fontFamily: serif ? 'Georgia, "Times New Roman", serif' : estilo.tipografia_texto,
					fontWeight: 900,
					fontSize: 84,
					lineHeight: 1.05,
					textTransform: serif ? 'none' : 'uppercase',
					textAlign: 'center',
				}}
			>
				{grupo.palabras.map((p, i) => {
					const activa = t >= p.inicio && t < (grupo.palabras[i + 1]?.inicio ?? grupo.fin);
					return (
						<span
							key={i}
							style={{
								color: activa ? estilo.color_primario : estilo.color_texto,
								transform: `translateY(${activa ? -6 : 0}px)`,
								WebkitTextStroke: '3px rgba(0,0,0,0.85)',
								paintOrder: 'stroke fill',
								textShadow: '0 6px 18px rgba(0,0,0,0.7)',
								display: 'inline-block',
							}}
						>
							{limpiar(p.palabra)}
						</span>
					);
				})}
			</div>
		</AbsoluteFill>
	);
};
