import { request } from './client';

export const libraryApi = {
    scanDirectory: (path) => request('/library/scan', {
        method: 'POST',
        body: JSON.stringify({ path }),
    }),
};
