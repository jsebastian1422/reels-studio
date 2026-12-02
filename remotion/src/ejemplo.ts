import {PropsReel} from './tipos';

// Props de ejemplo para `npm run studio` (sin voz ni video: fondos de color)
const frase = (texto: string, desde: number, paso = 0.32) =>
	texto.split(' ').map((palabra, i) => ({palabra, inicio: desde + i * paso, fin: desde + i * paso + paso - 0.04}));

const palabras = [
	...frase('Tres errores que arruinan tus reels', 0.1),
	...frase('Uno: un gancho que tarda en llegar', 3.2),
	...frase('Dos: subtítulos que nadie puede leer', 6.0),
	...frase('Tres: no decir qué hacer al final', 8.9),
	...frase('Guárdalo y síguenos para más', 11.6),
];

export const ejemplo: PropsReel = {
	id: 'ejemplo',
	version: 1,
	plantilla: 'lista',
	fps: 30,
	ancho: 1080,
	alto: 1920,
	duracionFrames: 30 * 14,
	duracionS: 14,
	voz: null,
	palabras,
	escenas: [
		{segmento: 'gancho', indice: null, inicio: 0, fin: 3.1, texto: '3 errores que arruinan tus reels', estilo: '', fondo: {tipo: 'color', valor: '#1C1C1E'}},
		{segmento: 'cuerpo[0]', indice: 0, inicio: 3.1, fin: 5.9, texto: 'Gancho lento', estilo: '', fondo: {tipo: 'color', valor: '#2C2C2E'}},
		{segmento: 'cuerpo[1]', indice: 1, inicio: 5.9, fin: 8.8, texto: 'Subtítulos ilegibles', estilo: '', fondo: {tipo: 'color', valor: '#1C1C1E'}},
		{segmento: 'cuerpo[2]', indice: 2, inicio: 8.8, fin: 11.5, texto: 'Sin llamado a la acción', estilo: '', fondo: {tipo: 'color', valor: '#2C2C2E'}},
		{segmento: 'cierre', indice: null, inicio: 11.5, fin: 14, texto: 'Guárdalo para tu próximo reel', estilo: '', fondo: {tipo: 'color', valor: '#1C1C1E'}},
	],
	musica: null,
	estilo: {
		color_primario: '#FFD60A',
		color_secundario: '#0A84FF',
		color_fondo: '#111111',
		color_texto: '#FFFFFF',
		tipografia_titulos: 'Avenir Next, Helvetica Neue, Arial, sans-serif',
		tipografia_texto: 'Avenir Next, Helvetica Neue, Arial, sans-serif',
		usuario: '@soyvillada_js',
	},
	cta: 'Guárdalo',
	zonaSegura: {arriba: 260, abajo: 440, lados: 70},
};
