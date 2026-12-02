import {Lottie, LottieAnimationData} from '@remotion/lottie';
import {AbsoluteFill, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import {CX, CY} from './util';

const TAM = 820;

// Animación Lottie del catálogo (los datos llegan dentro de props.json)
export const AnimLottie: React.FC<{datos: LottieAnimationData}> = ({datos}) => {
	const frame = useCurrentFrame();
	const {fps} = useVideoConfig();
	const aparece = spring({frame, fps, config: {damping: 15}});
	return (
		<AbsoluteFill>
			<div style={{position: 'absolute', left: CX - TAM / 2, top: CY - TAM / 2, width: TAM, height: TAM, transform: `scale(${aparece})`}}>
				<Lottie animationData={datos} loop style={{width: '100%', height: '100%'}} />
			</div>
		</AbsoluteFill>
	);
};
