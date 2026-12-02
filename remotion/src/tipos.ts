export type Palabra = {palabra: string; inicio: number; fin: number};

import type {LottieAnimationData} from '@remotion/lottie';

export type FondoAnimacion = {
	tipo: 'animacion';
	escena?: string | null; // escena dibujada con código (animaciones/catalogo.json)
	icono?: string | null; // nombre de Lucide en kebab-case
	lottie?: LottieAnimationData | null; // datos de la animación Lottie
	base?: string | null; // escena de fondo bajo el ícono o el Lottie
};

export type Fondo =
	| {tipo: 'color'; valor: string}
	| {tipo: 'video'; src: string}
	| FondoAnimacion;

export type Escena = {
	segmento: string;
	indice: number | null;
	inicio: number;
	fin: number;
	texto: string;
	estilo: string;
	fondo: Fondo;
};

export type Estilo = {
	color_primario: string;
	color_secundario: string;
	color_fondo: string;
	color_texto: string;
	tipografia_titulos: string;
	tipografia_texto: string;
	usuario: string;
};

export type Musica = {
	src: string;
	volumen: number;
	volumenDuck: number;
	fadeIn: number;
	fadeOut: number;
	pistaId: string;
	margenDb: number;
};

export type ZonaSegura = {arriba: number; abajo: number; lados: number};

export type Plantilla = 'lista' | 'tip' | 'dato' | 'historia';

export type PropsReel = {
	id: string;
	version: number;
	plantilla: Plantilla;
	fps: number;
	ancho: number;
	alto: number;
	duracionFrames: number;
	duracionS: number;
	voz: string | null;
	palabras: Palabra[];
	escenas: Escena[];
	musica: Musica | null;
	estilo: Estilo;
	cta: string;
	zonaSegura: ZonaSegura;
};

export type PropsPlantilla = {
	escena: Escena;
	estilo: Estilo;
	zona: ZonaSegura;
	cta: string;
	total: number; // número de escenas de cuerpo (para la plantilla lista)
};
