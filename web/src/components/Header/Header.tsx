import { useNavigate } from 'react-router-dom';
import { useTheme } from '../../contexts/ThemeContext';
import { useI18n } from '../../contexts/I18nContext';
import { useAuth } from '../../contexts/AuthContext';
import styles from './Header.module.css';

export default function Header() {
  const navigate = useNavigate();
  const { theme, toggleTheme } = useTheme();
  const { lang, setLang, t } = useI18n();
  const { logout } = useAuth();

  return (
    <header className={styles.header}>
      <div className={styles.left}>
        <div className={styles.logo} onClick={() => navigate('/')} style={{ cursor: 'pointer' }}>
          AI Drama <span className={styles.sep}>/</span>
          <span className={styles.accent}>/</span> Generator
        </div>
        <button className={styles.navBtn} onClick={() => navigate('/categories')}>
          {t('categories_title')}
        </button>
      </div>
      <div className={styles.controls}>
        <button className={styles.btn} onClick={toggleTheme}>
          {theme === 'dark' ? '\u2600' : '\u263E'}
        </button>
        <button
          className={styles.btn}
          onClick={() => setLang(lang === 'zh-CN' ? 'en' : 'zh-CN')}
        >
          {lang === 'zh-CN' ? 'EN' : '\u4E2D'}
        </button>
        <button className={styles.btn} onClick={logout}>
          {t('logout')}
        </button>
      </div>
    </header>
  );
}
