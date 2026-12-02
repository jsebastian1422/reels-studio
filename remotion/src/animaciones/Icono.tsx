import {createElement} from 'react';
import {icons} from 'lucide';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {Estilo} from '../tipos';
import {CX, CY} from './util';

const TAM = 560;

// "rocket" | "satellite-dish" → "Rocket" | "SatelliteDish"
export const nombreLucide = (nombre: string) =>
	nombre
		.split('-')
		.map((p) => p.charAt(0).toUpperCase() + p.slice(1))
		.join('');

// Ícono de Lucide que se dibuja trazo a trazo y luego flota con un halo
export const Icono: React.FC<{nombre: string; estilo: Estilo}> = ({nombre, estilo}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const nodo = icons[nombreLucide(nombre) as keyof typeof icons];
	if (!nodo) throw new Error(`Ícono de Lucide inexistente: ${nombre}`);
	const t = frame / fps;
	const aparece = spring({frame, fps, config: {damping: 14}});
	const flota = Math.sin(t * 1.4) * 14;
	const pulso = 1 + 0.04 * Math.sin(t * 2.2);
	return (
		<AbsoluteFill>
			<div
				style={{
					position: 'absolute',
					left: CX - TAM * 0.75,
					top: CY - TAM * 0.75 + flota,
					width: TAM * 1.5,
					height: TAM * 1.5,
					borderRadius: '50%',
					background: `radial-gradient(circle, ${estilo.color_primario}55 0%, ${estilo.color_primario}00 65%)`,
					transform: `scale(${aparece * pulso})`,
				}}
			/>
			<svg
				viewBox="0 0 24 24"
				width={TAM}
				height={TAM}
				style={{
					position: 'absolute',
					left: CX - TAM / 2,
					top: CY - TAM / 2 + flota,
					overflow: 'visible',
					filter: `drop-shadow(0 0 18px ${estilo.color_primario}aa)`,
					transform: `scale(${interpolate(aparece, [0, 1], [0.7, 1])})`,
				}}
				fill="none"
				stroke={estilo.color_primario}
				strokeWidth={1.4}
				strokeLinecap="round"
				strokeLinejoin="round"
			>
				{nodo.map(([etiqueta, atributos], i) => {
					const inicio = 0.15 + i * 0.12;
					const trazo = interpolate(t, [inicio, inicio + 0.9], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
					return createElement(etiqueta, {
						...atributos,
						key: i,
						pathLength: 1,
						strokeDasharray: 1,
						strokeDashoffset: trazo,
					});
				})}
			</svg>
		</AbsoluteFill>
	);
};
