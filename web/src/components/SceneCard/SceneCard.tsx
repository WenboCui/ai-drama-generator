import { useI18n } from '../../contexts/I18nContext';
import styles from './SceneCard.module.css';

interface Scene {
  scene_number: number;
  step1?: { status: string; shot_description?: string; [key: string]: any };
  step2?: { status: string; image_path?: string; [key: string]: any };
  step3?: { status: string; dialogue?: { lines: Array<{ character: string; text: string }> }; [key: string]: any };
  step4?: { status: string; video_prompt?: string; [key: string]: any };
  step5?: { status: string; video_path?: string; [key: string]: any };
}

interface SceneCardProps {
  scene: Scene;
  currentStep: number;
  onClick: () => void;
}

export type { Scene };

export default function SceneCard({ scene, currentStep, onClick }: SceneCardProps) {
  const { t } = useI18n();

  const stepKey = `step${currentStep}` as keyof Scene;
  const prevStepKey = `step${currentStep - 1}` as keyof Scene;
  const stepData = scene[stepKey] as any;
  const status: string = stepData?.status || 'not_started';
  const isLocked = currentStep > 1 && (!scene[prevStepKey] || (scene[prevStepKey] as any)?.status !== 'completed');

  const effectiveStatus = isLocked ? 'locked' : status;

  const badgeClass = (() => {
    switch (effectiveStatus) {
      case 'completed': return styles.badgeDone;
      case 'in_progress': return styles.badgeProgress;
      case 'failed': return styles.badgeFailed;
      case 'locked': return styles.badgeLocked;
      default: return styles.badgeDefault;
    }
  })();

  const badgeLabel = (() => {
    switch (effectiveStatus) {
      case 'completed': return t('completed');
      case 'in_progress': return t('in_progress');
      case 'failed': return t('failed');
      case 'locked': return t('locked');
      default: return t('not_started');
    }
  })();

  const sceneNumStr = scene.scene_number < 10
    ? `#0${scene.scene_number}`
    : `#${scene.scene_number}`;

  const renderPreview = () => {
    if (isLocked) {
      return <div className={styles.preview}>{t('complete_step_first')}</div>;
    }

    switch (currentStep) {
      case 1: {
        const desc = scene.step1?.shot_description || '';
        return desc
          ? <div className={styles.preview}>{desc.slice(0, 80)}{desc.length > 80 ? '...' : ''}</div>
          : <div className={styles.preview}>--</div>;
      }
      case 2: {
        const imgPath = scene.step2?.image_path;
        return imgPath
          ? <img className={styles.thumbnail} src={imgPath} alt={`Scene ${scene.scene_number}`} />
          : <div className={styles.placeholder}>IMAGE</div>;
      }
      case 3: {
        const lines = scene.step3?.dialogue?.lines;
        if (lines && lines.length > 0) {
          const first = lines[0];
          return <div className={styles.preview}>{first.character}: {first.text}</div>;
        }
        return <div className={styles.preview}>--</div>;
      }
      case 4: {
        const prompt = scene.step4?.video_prompt || '';
        return prompt
          ? <div className={styles.preview}>{prompt.slice(0, 80)}{prompt.length > 80 ? '...' : ''}</div>
          : <div className={styles.preview}>--</div>;
      }
      case 5: {
        const videoPath = scene.step5?.video_path;
        return videoPath
          ? <div className={styles.preview}>{t('video')}</div>
          : <div className={styles.placeholder}>VIDEO</div>;
      }
      default:
        return null;
    }
  };

  return (
    <div
      className={`${styles.card} ${isLocked ? styles.locked : ''}`}
      onClick={onClick}
    >
      <div className={styles.header}>
        <span className={styles.sceneNum}>{sceneNumStr}</span>
        <span className={`${styles.badge} ${badgeClass}`}>{badgeLabel}</span>
      </div>
      {renderPreview()}
    </div>
  );
}
