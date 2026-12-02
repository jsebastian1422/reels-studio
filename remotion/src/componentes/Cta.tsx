import {interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {Estilo} from '../tipos';

export const Cta: React.FC<{texto: string; estilo: Estilo; retraso?: number}> = ({texto, estilo, retraso = 8}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const s = spring({frame: frame - retraso, fps, config: {damping: 12}});
	const latido = 1 + 0.03 * Math.sin(Math.max(0, frame - retraso - 20) / 6);
	return (
		<div
			style={{
				alignSelf: 'center',
				padding: '22px 46px',
				borderRadius: 999,
				backgroundColor: estilo.color_primario,
				color: '#111',
				fontFamily: estilo.tipografia_titulos,
				fontWeight: 800,
				fontSize: 50,
				transform: `scale(${interpolate(s, [0, 1], [0.6, 1]) * latido})`,
				opacity: s,
				boxShadow: '0 10px 40px rgba(0,0,0,0.35)',
			}}
		>
			{texto}
		</div>
	);
};
