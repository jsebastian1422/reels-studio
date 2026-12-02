import {AbsoluteFill, Html5Audio, Sequence, staticFile} from 'remotion';
import {BarraProgreso} from './componentes/BarraProgreso';
import {Fondo} from './componentes/Fondo';
import {Musica} from './componentes/Musica';
import {Subtitulos} from './componentes/Subtitulos';
import {Transicion} from './componentes/Transicion';
import {Dato} from './plantillas/Dato';
import {Historia} from './plantillas/Historia';
import {Lista} from './plantillas/Lista';
import {Tip} from './plantillas/Tip';
import {Plantilla, PropsPlantilla, PropsReel} from './tipos';

const PLANTILLAS: Record<Plantilla, React.FC<PropsPlantilla>> = {
	lista: Lista,
	tip: Tip,
	dato: Dato,
	historia: Historia,
};

export const Reel: React.FC<PropsReel> = (props) => {
	const {fps, escenas, estilo, zonaSegura, plantilla, palabras} = props;
	const Capa = PLANTILLAS[plantilla] ?? Lista;
	const totalCuerpo = escenas.filter((e) => e.indice !== null).length;
	const oscuro = plantilla === 'historia';

	return (
		<AbsoluteFill style={{backgroundColor: estilo.color_fondo}}>
			{escenas.map((escena, i) => {
				const desde = Math.round(escena.inicio * fps);
				const hasta = i === escenas.length - 1 ? props.duracionFrames : Math.round(escena.fin * fps);
				return (
					<Sequence key={`${escena.segmento}-${i}`} from={desde} durationInFrames={Math.max(1, hasta - desde)}>
						<Transicion tipo={oscuro ? 'lenta' : 'rapida'} primera={i === 0}>
							<Fondo fondo={escena.fondo} oscurecer={oscuro ? 0.55 : 0.35} estilo={estilo} />
							<Capa escena={escena} estilo={estilo} zona={zonaSegura} cta={props.cta} total={totalCuerpo} />
						</Transicion>
					</Sequence>
				);
			})}
			<Subtitulos palabras={palabras} estilo={estilo} zona={zonaSegura} serif={oscuro} />
			<BarraProgreso estilo={estilo} zona={zonaSegura} />
			{props.voz ? <Html5Audio src={staticFile(props.voz)} /> : null}
			{props.musica ? <Musica musica={props.musica} palabras={palabras} duracionFrames={props.duracionFrames} /> : null}
		</AbsoluteFill>
	);
};
