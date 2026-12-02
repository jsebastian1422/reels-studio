import {Composition} from 'remotion';
import {Reel} from './Reel';
import {PropsReel} from './tipos';
import {ejemplo} from './ejemplo';

// Una sola composición: la plantilla y la duración salen de props.json (core/producir.py)
export const Root: React.FC = () => {
	return (
		<Composition
			id="Reel"
			component={Reel}
			width={1080}
			height={1920}
			fps={30}
			durationInFrames={ejemplo.duracionFrames}
			defaultProps={ejemplo}
			calculateMetadata={({props}: {props: PropsReel}) => ({
				durationInFrames: Math.max(1, props.duracionFrames),
				fps: props.fps,
				width: props.ancho,
				height: props.alto,
			})}
		/>
	);
};
