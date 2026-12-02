import {AbsoluteFill} from 'remotion';
import {Estilo, FondoAnimacion} from '../tipos';
import {AnimLottie} from './AnimLottie';
import {AgujeroNegro} from './escenas/AgujeroNegro';
import {Asteroides} from './escenas/Asteroides';
import {Astronauta} from './escenas/Astronauta';
import {Cohete} from './escenas/Cohete';
import {CieloEstrellado, Nebulosa} from './escenas/Estrellas';
import {Galaxia} from './escenas/Galaxia';
import {Luna} from './escenas/Luna';
import {Planeta} from './escenas/Planeta';
import {SistemaSolar} from './escenas/SistemaSolar';
import {Sol} from './escenas/Sol';
import {Icono} from './Icono';

// Escenas dibujadas con código. Los ids deben coincidir con animaciones/catalogo.json
export const ESCENAS: Record<string, React.FC> = {
	'cielo-estrellado': CieloEstrellado,
	nebulosa: Nebulosa,
	galaxia: Galaxia,
	'sistema-solar': SistemaSolar,
	'planeta-tierra': () => <Planeta variante="tierra" />,
	'planeta-marte': () => <Planeta variante="marte" />,
	'planeta-jupiter': () => <Planeta variante="jupiter" />,
	'planeta-saturno': () => <Planeta variante="saturno" />,
	luna: Luna,
	sol: Sol,
	'agujero-negro': AgujeroNegro,
	cohete: Cohete,
	astronauta: Astronauta,
	asteroides: Asteroides,
};

// Base para íconos y Lottie: una escena del catálogo o un degradado con los colores de la marca
const Base: React.FC<{base?: string | null; estilo: Estilo}> = ({base, estilo}) => {
	const Escena = base ? ESCENAS[base] : null;
	if (Escena) return <Escena />;
	return (
		<AbsoluteFill
			style={{background: `radial-gradient(ellipse at 50% 50%, ${estilo.color_secundario}55 0%, ${estilo.color_fondo} 60%, #000 120%)`}}
		/>
	);
};

export const Animacion: React.FC<{fondo: FondoAnimacion; estilo: Estilo}> = ({fondo, estilo}) => {
	if (fondo.escena) {
		const Escena = ESCENAS[fondo.escena];
		if (!Escena) throw new Error(`Escena animada inexistente: ${fondo.escena}`);
		return <Escena />;
	}
	return (
		<AbsoluteFill>
			<Base base={fondo.base} estilo={estilo} />
			{fondo.icono ? <Icono nombre={fondo.icono} estilo={estilo} /> : null}
			{fondo.lottie ? <AnimLottie datos={fondo.lottie} /> : null}
		</AbsoluteFill>
	);
};
