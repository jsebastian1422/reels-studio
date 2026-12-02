import {useCurrentFrame, useVideoConfig} from 'remotion';
import {Estilo, ZonaSegura} from '../tipos';

export const BarraProgreso: React.FC<{estilo: Estilo; zona: ZonaSegura}> = ({estilo, zona}) => {
	const frame = useCurrentFrame();
	const {durationInFrames, width} = useVideoConfig();
	const ancho = width - zona.lados * 2;
	return (
		<div
			style={{
				position: 'absolute',
				top: zona.arriba,
				left: zona.lados,
				width: ancho,
				height: 10,
				borderRadius: 5,
				backgroundColor: 'rgba(255,255,255,0.22)',
				overflow: 'hidden',
			}}
		>
			<div
				style={{
					width: `${Math.min(100, (frame / Math.max(1, durationInFrames - 1)) * 100)}%`,
					height: '100%',
					backgroundColor: estilo.color_primario,
					borderRadius: 5,
				}}
			/>
		</div>
	);
};
