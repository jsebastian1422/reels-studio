import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {Cta} from '../componentes/Cta';
import {Titulo} from '../componentes/Titulo';
import {PropsPlantilla} from '../tipos';

// Tip: etiqueta y tarjeta de vidrio con la idea clave
export const Tip: React.FC<PropsPlantilla> = ({escena, estilo, zona, cta}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const s = spring({frame, fps, config: {damping: 15}});
	const esGancho = escena.segmento === 'gancho';
	const esCierre = escena.segmento === 'cierre';
	const etiqueta = esGancho ? 'TIP' : esCierre ? 'RECUERDA' : `PASO ${(escena.indice ?? 0) + 1}`;

	return (
		<AbsoluteFill>
			<div
				style={{
					position: 'absolute',
					top: zona.arriba + 70,
					left: zona.lados,
					right: zona.lados,
					display: 'flex',
					flexDirection: 'column',
					gap: 34,
				}}
			>
				<div
					style={{
						alignSelf: 'flex-start',
						padding: '12px 30px',
						borderRadius: 14,
						backgroundColor: estilo.color_secundario,
						color: '#fff',
						fontFamily: estilo.tipografia_titulos,
						fontWeight: 800,
						fontSize: 44,
						letterSpacing: 4,
						transform: `translateX(${interpolate(s, [0, 1], [-300, 0])}px)`,
					}}
				>
					💡 {etiqueta}
				</div>
				<div
					style={{
						padding: '44px 44px',
						borderRadius: 36,
						backgroundColor: 'rgba(17,17,17,0.55)',
						border: `3px solid ${estilo.color_primario}55`,
						backdropFilter: 'blur(14px)',
						transform: `translateY(${interpolate(s, [0, 1], [80, 0])}px)`,
						opacity: s,
					}}
				>
					<Titulo texto={escena.texto} tamano={esGancho ? 96 : 80} color={estilo.color_texto} resalte={estilo.color_primario} fuente={estilo.tipografia_titulos} retraso={4} alinear="left" />
				</div>
				{esCierre ? <Cta texto={cta} estilo={estilo} /> : null}
			</div>
		</AbsoluteFill>
	);
};
