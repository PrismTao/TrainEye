function getAuthToken() {
    const accessToken = localStorage.getItem('access_token');
    const tokenType = localStorage.getItem('token_type') || 'bearer';
    return accessToken ? `${tokenType} ${accessToken}` : null;
}

function appendToken(url) {
    const token = localStorage.getItem('access_token');
    if (token) {
        const separator = url.includes('?') ? '&' : '?';
        return url + separator + 'token=' + encodeURIComponent(token);
    }
    return url;
}

function authenticatedFetch(url, options = {}) {
    const authToken = getAuthToken();
    if (!authToken) {
        window.location.href = '/login';
        return Promise.reject(new Error('Not authenticated'));
    }
    options.headers = options.headers || {};
    options.headers['Authorization'] = authToken;
    return fetch(url, options).then(response => {
        if (response.status === 401) {
            if (typeof window.logout === 'function') {
                window.logout();
            } else {
                localStorage.removeItem('access_token');
                localStorage.removeItem('token_type');
                window.location.href = '/login';
            }
            throw new Error('Authentication failed');
        }
        return response;
    });
}
