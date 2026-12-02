import {AbsoluteFill, interpolate, useCurrentFrame} from 'remotion';

// Entrada de cada escena: corte con fundido rápido o fundido lento (historia)
export const Transicion: React.FC<{tipo: 'rapida' | 'lenta'; primera: boolean; children: React.ReactNode}> = ({
	tipo,
	primera,
	children,
}) => {
	const frame = useCurrentFrame();
	const largo = tipo === 'lenta' ? 14 : 6;
	const opacidad = primera ? 1 : interpolate(frame, [0, largo], [0, 1], {extrapolateRight: 'clamp'});
	const escala = primera ? 1 : interpolate(frame, [0, largo], [1.03, 1], {extrapolateRight: 'clamp'});
	return <AbsoluteFill style={{opacity: opacidad, transform: `scale(${escala})`}}>{children}</AbsoluteFill>;
};
