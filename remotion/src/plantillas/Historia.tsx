import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {Cta} from '../componentes/Cta';
import {PropsPlantilla} from '../tipos';

// Historia: estética cinematográfica con franjas, viñeta y texto serif que aparece despacio
export const Historia: React.FC<PropsPlantilla> = ({escena, estilo, zona, cta}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const aparicion = interpolate(frame, [4, fps * 0.8], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
	const esGancho = escena.segmento === 'gancho';
	const capitulo = esGancho ? '' : escena.segmento === 'cierre' ? 'FIN' : `CAPÍTULO ${(escena.indice ?? 0) + 1}`;

	return (
		<AbsoluteFill>
			<AbsoluteFill style={{background: 'radial-gradient(ellipse at center, transparent 45%, rgba(0,0,0,0.75) 100%)'}} />
			<div style={{position: 'absolute', top: 0, left: 0, right: 0, height: 120, backgroundColor: '#000'}} />
			<div style={{position: 'absolute', bottom: 0, left: 0, right: 0, height: 120, backgroundColor: '#000'}} />
			<div
				style={{
					position: 'absolute',
					top: zona.arriba + 90,
					left: zona.lados + 20,
					right: zona.lados + 20,
					display: 'flex',
					flexDirection: 'column',
					alignItems: 'center',
					gap: 28,
					opacity: aparicion,
					transform: `translateY(${interpolate(aparicion, [0, 1], [30, 0])}px)`,
				}}
			>
				{capitulo ? (
					<div style={{fontFamily: estilo.tipografia_titulos, fontSize: 36, letterSpacing: 12, color: estilo.color_primario, fontWeight: 600}}>
						{capitulo}
					</div>
				) : null}
				<div
					style={{
						fontFamily: 'Georgia, "Times New Roman", serif',
						fontStyle: 'italic',
						fontSize: esGancho ? 96 : 78,
						lineHeight: 1.15,
						color: estilo.color_texto,
						textAlign: 'center',
						textShadow: '0 6px 30px rgba(0,0,0,0.8)',
					}}
				>
					{escena.texto}
				</div>
				{escena.segmento === 'cierre' ? <Cta texto={cta} estilo={estilo} retraso={18} /> : null}
			</div>
		</AbsoluteFill>
	);
};
