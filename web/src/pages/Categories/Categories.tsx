import { useState, useEffect, type FormEvent } from 'react';
import { api } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import styles from './Categories.module.css';

interface Category {
  id: string;
  name: string;
  description?: string;
  created_at: string;
}

export default function Categories() {
  const { t } = useI18n();
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newName, setNewName] = useState('');
  const [newDescription, setNewDescription] = useState('');

  const fetchCategories = async () => {
    try {
      setLoading(true);
      setError('');
      const data = await api.get<Category[]>('/api/categories');
      setCategories(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchCategories();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await api.post('/api/categories', { name: newName, description: newDescription });
      setNewName('');
      setNewDescription('');
      setShowCreateForm(false);
      await fetchCategories();
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    }
  };

  const handleDelete = async (id: string) => {
    if (!window.confirm(t('confirm_delete'))) return;
    try {
      await api.delete(`/api/categories/${id}`);
      await fetchCategories();
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    }
  };

  if (loading) {
    return <div className={styles.center}>{t('loading')}</div>;
  }

  return (
    <div className={styles.container}>
      <div className={styles.toolbar}>
        <h1 className={styles.title}>{t('categories_title')}</h1>
        <button
          className={styles.createBtn}
          onClick={() => setShowCreateForm(!showCreateForm)}
        >
          + {t('create_category')}
        </button>
      </div>

      {error && <div className={styles.error}>{error}</div>}

      {showCreateForm && (
        <form className={styles.createForm} onSubmit={handleCreate}>
          <input
            className={styles.input}
            type="text"
            placeholder={t('category_name')}
            value={newName}
            onChange={e => setNewName(e.target.value)}
            required
          />
          <textarea
            className={styles.textarea}
            placeholder={t('description')}
            value={newDescription}
            onChange={e => setNewDescription(e.target.value)}
            rows={3}
          />
          <div className={styles.formActions}>
            <button className={styles.submitBtn} type="submit">
              {t('create_category')}
            </button>
            <button
              className={styles.cancelBtn}
              type="button"
              onClick={() => setShowCreateForm(false)}
            >
              {t('cancel')}
            </button>
          </div>
        </form>
      )}

      {categories.length === 0 ? (
        <div className={styles.empty}>
          <p>{t('no_categories')}</p>
        </div>
      ) : (
        <div className={styles.grid}>
          {categories.map(category => (
            <div key={category.id} className={styles.card}>
              <div className={styles.cardHeader}>
                <h3 className={styles.cardTitle}>{category.name}</h3>
                <button
                  className={styles.deleteBtn}
                  onClick={() => handleDelete(category.id)}
                  title={t('delete_category')}
                >
                  x
                </button>
              </div>
              {category.description && (
                <div className={styles.cardMeta}>
                  <span>{category.description}</span>
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
