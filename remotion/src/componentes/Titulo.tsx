import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';

// Texto en pantalla con entrada por palabras (rebote suave)
export const Titulo: React.FC<{
	texto: string;
	tamano: number;
	color: string;
	resalte: string;
	fuente: string;
	peso?: number;
	cursiva?: boolean;
	retraso?: number;
	alinear?: 'center' | 'left';
}> = ({texto, tamano, color, resalte, fuente, peso = 800, cursiva = false, retraso = 0, alinear = 'center'}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const palabras = texto.split(/\s+/).filter(Boolean);
	// Palabras con número o en mayúsculas sostenidas se resaltan con el color primario
	const destacar = (p: string) => /\d/.test(p) || (p.length > 2 && p === p.toUpperCase() && /[A-ZÁÉÍÓÚÑ]/.test(p));
	return (
		<div
			style={{
				fontFamily: fuente,
				fontSize: tamano,
				fontWeight: peso,
				fontStyle: cursiva ? 'italic' : 'normal',
				lineHeight: 1.08,
				letterSpacing: -1,
				color,
				textAlign: alinear,
				textShadow: '0 4px 24px rgba(0,0,0,0.55)',
				display: 'flex',
				flexWrap: 'wrap',
				justifyContent: alinear === 'center' ? 'center' : 'flex-start',
				gap: `0 ${tamano * 0.26}px`,
			}}
		>
			{palabras.map((p, i) => {
				const s = spring({frame: frame - retraso - i * 2, fps, config: {damping: 14, stiffness: 160}});
				return (
					<span
						key={i}
						style={{
							display: 'inline-block',
							opacity: interpolate(s, [0, 1], [0, 1]),
							transform: `translateY(${interpolate(s, [0, 1], [tamano * 0.4, 0])}px)`,
							color: destacar(p) ? resalte : color,
						}}
					>
						{p}
					</span>
				);
			})}
		</div>
	);
};
