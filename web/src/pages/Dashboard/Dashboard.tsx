import { useState, useEffect, type FormEvent } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { api } from '../../api/client';
import { useI18n } from '../../contexts/I18nContext';
import styles from './Dashboard.module.css';

interface Project {
  id: string;
  name: string;
  script?: string;
  created_at: string;
  scene_count?: number;
}

interface Category {
  id: string;
  name: string;
  description?: string;
}

export default function Dashboard() {
  const { t } = useI18n();
  const navigate = useNavigate();
  const [projects, setProjects] = useState<Project[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newName, setNewName] = useState('');
  const [newScript, setNewScript] = useState('');
  const [newCategoryId, setNewCategoryId] = useState('');

  const fetchProjects = async () => {
    try {
      setLoading(true);
      setError('');
      const data = await api.get<Project[] | { projects: Project[] }>('/api/projects');
      // Handle both array and wrapped response formats
      const list = Array.isArray(data) ? data : (data as any).projects || [];
      setProjects(list);
      const cats = await api.get<Category[]>('/api/categories');
      setCategories(Array.isArray(cats) ? cats : []);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchProjects();
  }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    try {
      const project = await api.post<{ id: string }>('/api/projects', { name: newName, script: newScript, category_id: newCategoryId });
      setNewName('');
      setNewScript('');
      setNewCategoryId('');
      setShowCreateForm(false);
      navigate(`/project/${project.id}/characters`);
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    }
  };

  const handleDelete = async (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!window.confirm(t('confirm_delete'))) return;
    try {
      await api.delete(`/api/projects/${id}`);
      await fetchProjects();
    } catch (err) {
      setError(err instanceof Error ? err.message : t('error'));
    }
  };

  const formatDate = (dateStr: string) => {
    try {
      return new Date(dateStr).toLocaleDateString();
    } catch {
      return dateStr;
    }
  };

  if (loading) {
    return <div className={styles.center}>{t('loading')}</div>;
  }

  return (
    <div className={styles.container}>
      <div className={styles.toolbar}>
        <h1 className={styles.title}>{t('projects')}</h1>
        <button
          className={styles.createBtn}
          onClick={() => setShowCreateForm(!showCreateForm)}
        >
          + {t('create_project')}
        </button>
      </div>

      {error && <div className={styles.error}>{error}</div>}

      {showCreateForm && (
        <form className={styles.createForm} onSubmit={handleCreate}>
          <input
            className={styles.input}
            type="text"
            placeholder={t('project_name')}
            value={newName}
            onChange={e => setNewName(e.target.value)}
            required
          />
          {categories.length === 0 ? (
            <div className={styles.error}>
              {t('no_category_hint')} — <Link to="/categories">{t('categories_title')}</Link>
            </div>
          ) : (
            <select
              className={styles.input}
              value={newCategoryId}
              onChange={e => setNewCategoryId(e.target.value)}
              required
            >
              <option value="">{t('select_category')}</option>
              {categories.map(cat => (
                <option key={cat.id} value={cat.id}>{cat.name}</option>
              ))}
            </select>
          )}
          <textarea
            className={styles.textarea}
            placeholder={t('script')}
            value={newScript}
            onChange={e => setNewScript(e.target.value)}
            rows={4}
          />
          <div className={styles.formActions}>
            <button className={styles.submitBtn} type="submit">
              {t('create_project')}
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

      {projects.length === 0 ? (
        <div className={styles.empty}>
          <p>{t('no_projects')}</p>
        </div>
      ) : (
        <div className={styles.grid}>
          {projects.map(project => (
            <div
              key={project.id}
              className={styles.card}
              onClick={() => navigate(`/project/${project.id}/characters`)}
            >
              <div className={styles.cardHeader}>
                <h3 className={styles.cardTitle}>{project.name}</h3>
                <button
                  className={styles.deleteBtn}
                  onClick={e => handleDelete(project.id, e)}
                  title={t('delete_project')}
                >
                  x
                </button>
              </div>
              <div className={styles.cardMeta}>
                <span>{t('created_at')}: {formatDate(project.created_at)}</span>
                {project.scene_count !== undefined && (
                  <span>{t('scenes_progress')}: {project.scene_count}</span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
