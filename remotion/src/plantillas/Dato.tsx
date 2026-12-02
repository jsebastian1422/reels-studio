import {AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig} from 'remotion';
import {Cta} from '../componentes/Cta';
import {Titulo} from '../componentes/Titulo';
import {PropsPlantilla} from '../tipos';

const NUMERO = /(\d[\d.,]*)\s*(%|x|k|mil|millones)?/i;

// Separa la cifra principal del texto para mostrarla en grande con conteo animado
const separar = (texto: string) => {
	const m = texto.match(NUMERO);
	if (!m || m.index === undefined) return null;
	const valor = parseFloat(m[1].replace(/\./g, '').replace(',', '.'));
	const decimales = m[1].includes(',') ? m[1].split(',')[1].length : 0;
	const resto = (texto.slice(0, m.index) + texto.slice(m.index + m[0].length)).replace(/\s+/g, ' ').trim();
	return {valor, decimales, sufijo: m[2] ?? '', resto};
};

export const Dato: React.FC<PropsPlantilla> = ({escena, estilo, zona, cta}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const dato = separar(escena.texto);
	const progreso = interpolate(frame, [0, fps * 0.9], [0, 1], {extrapolateRight: 'clamp', easing: (x) => 1 - Math.pow(1 - x, 3)});
	const area = {position: 'absolute' as const, top: zona.arriba + 70, left: zona.lados, right: zona.lados};

	return (
		<AbsoluteFill>
			<div style={{...area, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 20}}>
				{dato ? (
					<>
						<div
							style={{
								fontFamily: estilo.tipografia_titulos,
								fontWeight: 900,
								fontSize: 250,
								lineHeight: 1,
								color: estilo.color_primario,
								fontVariantNumeric: 'tabular-nums',
								textShadow: '0 10px 50px rgba(0,0,0,0.5)',
							}}
						>
							{(dato.valor * progreso).toLocaleString('es-CO', {
								minimumFractionDigits: dato.decimales,
								maximumFractionDigits: dato.decimales,
							})}
							<span style={{fontSize: 140}}>{dato.sufijo}</span>
						</div>
						<div style={{width: interpolate(progreso, [0, 1], [0, 360]), height: 10, borderRadius: 5, backgroundColor: estilo.color_secundario}} />
						{dato.resto ? <Titulo texto={dato.resto} tamano={74} color={estilo.color_texto} resalte={estilo.color_primario} fuente={estilo.tipografia_titulos} retraso={10} /> : null}
					</>
				) : (
					<Titulo texto={escena.texto} tamano={98} color={estilo.color_texto} resalte={estilo.color_primario} fuente={estilo.tipografia_titulos} />
				)}
				{escena.segmento === 'cierre' ? <Cta texto={cta} estilo={estilo} retraso={14} /> : null}
			</div>
		</AbsoluteFill>
	);
};
