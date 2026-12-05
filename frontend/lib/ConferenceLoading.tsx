import styles from '../styles/Conference.module.css';

export function ConferenceLoading({
  message = 'Подключаемся к конференции…',
}: {
  message?: string;
}) {
  return (
    <div
      className={styles.loadingScreen}
      data-lk-theme="default"
      role="status"
      aria-live="polite"
      aria-busy="true"
    >
      <svg className="lk-spinner" width={48} height={48} viewBox="0 0 16 16" aria-hidden="true">
        {Array.from({ length: 12 }, (_, index) => (
          <path
            key={index}
            d="M8 1v2"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            opacity={(index + 1) / 12}
            transform={`rotate(${index * 30} 8 8)`}
          />
        ))}
      </svg>
      <p>{message}</p>
    </div>
  );
}
