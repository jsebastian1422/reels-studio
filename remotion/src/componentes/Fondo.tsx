import {AbsoluteFill, Html5Video, interpolate, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import {Animacion} from '../animaciones';
import {Estilo, Fondo as TipoFondo} from '../tipos';

// Fondo de una escena: clip (stock o propio) con zoom lento, o color plano con degradado sutil
export const Fondo: React.FC<{fondo: TipoFondo; oscurecer: number; estilo: Estilo}> = ({fondo, oscurecer, estilo}) => {
	const frame = useCurrentFrame();
	const {durationInFrames} = useVideoConfig();
	const zoom = interpolate(frame, [0, Math.max(durationInFrames, 90)], [1.04, 1.12]);

	if (fondo.tipo === 'animacion') {
		return (
			<AbsoluteFill>
				<Animacion fondo={fondo} estilo={estilo} />
				{/* velo superior para que el título se lea sobre la ilustración */}
				<AbsoluteFill style={{background: 'linear-gradient(180deg, rgba(0,0,0,0.55) 0%, rgba(0,0,0,0) 32%)'}} />
			</AbsoluteFill>
		);
	}
	if (fondo.tipo === 'color') {
		return (
			<AbsoluteFill
				style={{background: `radial-gradient(ellipse at 50% 35%, ${fondo.valor}ee 0%, ${fondo.valor} 55%, #000000 140%)`}}
			/>
		);
	}
	return (
		<AbsoluteFill style={{overflow: 'hidden', backgroundColor: '#000'}}>
			<Html5Video
				src={staticFile(fondo.src)}
				muted
				loop
				style={{width: '100%', height: '100%', objectFit: 'cover', transform: `scale(${zoom})`}}
			/>
			<AbsoluteFill
				style={{
					background: `linear-gradient(180deg, rgba(0,0,0,${oscurecer + 0.15}) 0%, rgba(0,0,0,${oscurecer * 0.6}) 40%, rgba(0,0,0,${oscurecer + 0.25}) 100%)`,
				}}
			/>
		</AbsoluteFill>
	);
};
