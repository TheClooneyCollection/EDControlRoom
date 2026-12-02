// Transport mechanics only: each page keeps its existing retry/auth policy.
export function sessionUrl(params, location) {
  const protocol = location.protocol === "https:" ? "wss:" : "ws:";
  return `${protocol}//${location.host}/session?${params.toString()}`;
}

export function createSessionConnection({openSocket, schedule, cancel}) {
  let retryTimer = null;
  return {
    connect(url) { return openSocket(url); },
    get retryPending() { return retryTimer !== null; },
    retry(connect, delay) {
      retryTimer = schedule(() => {
        retryTimer = null;
        connect();
      }, delay);
    },
    cancelRetry() {
      if (retryTimer !== null) cancel(retryTimer);
      retryTimer = null;
    },
  };
}
