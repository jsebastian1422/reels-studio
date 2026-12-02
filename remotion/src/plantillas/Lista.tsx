import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {Cta} from '../componentes/Cta';
import {Titulo} from '../componentes/Titulo';
import {PropsPlantilla} from '../tipos';

// Lista numerada: cada punto del cuerpo lleva su número grande y un indicador de avance
export const Lista: React.FC<PropsPlantilla> = ({escena, estilo, zona, cta, total}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const s = spring({frame, fps, config: {damping: 12}});
	const area = {position: 'absolute' as const, top: zona.arriba + 70, left: zona.lados, right: zona.lados};

	if (escena.indice === null) {
		const esCierre = escena.segmento === 'cierre';
		return (
			<AbsoluteFill>
				<div style={{...area, display: 'flex', flexDirection: 'column', gap: 40}}>
					<Titulo texto={escena.texto} tamano={esCierre ? 82 : 104} color={estilo.color_texto} resalte={estilo.color_primario} fuente={estilo.tipografia_titulos} />
					{esCierre ? <Cta texto={cta} estilo={estilo} /> : null}
				</div>
			</AbsoluteFill>
		);
	}
	return (
		<AbsoluteFill>
			<div style={{...area, display: 'flex', flexDirection: 'column', alignItems: 'flex-start', gap: 26}}>
				<div style={{display: 'flex', gap: 12}}>
					{Array.from({length: total}).map((_, i) => (
						<div
							key={i}
							style={{
								width: i === escena.indice ? 54 : 18,
								height: 18,
								borderRadius: 9,
								backgroundColor: i <= (escena.indice ?? 0) ? estilo.color_primario : 'rgba(255,255,255,0.3)',
							}}
						/>
					))}
				</div>
				<div
					style={{
						fontFamily: estilo.tipografia_titulos,
						fontWeight: 900,
						fontSize: 260,
						lineHeight: 0.9,
						color: estilo.color_primario,
						transform: `scale(${interpolate(s, [0, 1], [0.4, 1])}) rotate(${interpolate(s, [0, 1], [-12, 0])}deg)`,
						transformOrigin: 'left center',
						textShadow: '0 10px 40px rgba(0,0,0,0.5)',
					}}
				>
					{(escena.indice ?? 0) + 1}
				</div>
				<Titulo texto={escena.texto} tamano={86} color={estilo.color_texto} resalte={estilo.color_primario} fuente={estilo.tipografia_titulos} retraso={5} alinear="left" />
			</div>
		</AbsoluteFill>
	);
};
