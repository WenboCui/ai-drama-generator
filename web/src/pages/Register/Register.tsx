import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../contexts/AuthContext';
import { useI18n } from '../../contexts/I18nContext';
import styles from './Register.module.css';

export default function Register() {
  const { register } = useAuth();
  const { t } = useI18n();
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [inviteCode, setInviteCode] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');
    try {
      await register(username, password, inviteCode);
      navigate('/login');
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    }
  };

  return (
    <div className={styles.container}>
      <form className={styles.card} onSubmit={handleSubmit}>
        <h1 className={styles.title}>{t('register')}</h1>
        {error && <div className={styles.error}>{error}</div>}
        <input
          className={styles.input}
          type="text"
          placeholder={t('username')}
          value={username}
          onChange={e => setUsername(e.target.value)}
          required
        />
        <input
          className={styles.input}
          type="password"
          placeholder={t('password')}
          value={password}
          onChange={e => setPassword(e.target.value)}
          required
        />
        <input
          className={styles.input}
          type="text"
          placeholder={t('invite_code')}
          value={inviteCode}
          onChange={e => setInviteCode(e.target.value)}
          required
        />
        <button className={styles.button} type="submit">{t('submit')}</button>
        <div className={styles.link}>
          <Link to="/login">{t('have_account')}</Link>
        </div>
      </form>
    </div>
  );
}
