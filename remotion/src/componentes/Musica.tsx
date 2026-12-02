import {useMemo} from 'react';
import {Html5Audio, interpolate, staticFile, useVideoConfig} from 'remotion';
import {Musica as TipoMusica, Palabra} from '../tipos';

const RELLENO = 0.15; // margen alrededor de la voz
const UNIR = 0.5; // pausas más cortas que esto no suben la música
const RAMPA = 0.25; // duración de la subida/bajada del ducking

type Tramo = [number, number];

const tramosDeVoz = (palabras: Palabra[]): Tramo[] => {
	const tramos: Tramo[] = [];
	for (const p of palabras) {
		const a = p.inicio - RELLENO;
		const b = p.fin + RELLENO;
		const ultimo = tramos[tramos.length - 1];
		if (ultimo && a - ultimo[1] < UNIR) ultimo[1] = Math.max(ultimo[1], b);
		else tramos.push([a, b]);
	}
	return tramos;
};

// Música de ambientación con ducking a partir de palabras.json y fundidos de entrada/salida
export const Musica: React.FC<{musica: TipoMusica; palabras: Palabra[]; duracionFrames: number}> = ({
	musica,
	palabras,
	duracionFrames,
}) => {
	const {fps} = useVideoConfig();
	const tramos = useMemo(() => tramosDeVoz(palabras), [palabras]);
	const total = duracionFrames / fps;

	const volumen = (frame: number) => {
		const t = frame / fps;
		// distancia al tramo de voz más cercano (0 si estamos dentro)
		let distancia = Infinity;
		for (const [a, b] of tramos) {
			distancia = Math.min(distancia, t < a ? a - t : t > b ? t - b : 0);
		}
		const mezcla = interpolate(distancia, [0, RAMPA], [0, 1], {extrapolateRight: 'clamp'});
		const base = musica.volumenDuck + (musica.volumen - musica.volumenDuck) * mezcla;
		const fadeIn = interpolate(t, [0, musica.fadeIn], [0, 1], {extrapolateRight: 'clamp'});
		const fadeOut = interpolate(t, [total - musica.fadeOut, total], [1, 0], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp'});
		return base * fadeIn * fadeOut;
	};

	return <Html5Audio src={staticFile(musica.src)} volume={volumen} />;
};
