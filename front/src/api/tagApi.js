import { request } from './client';

export const tagApi = {
    getTags: () => request('/tags/'),

    createTag: (name, color = "#42b983") => request('/tags/', {
        method: 'POST',
        body: JSON.stringify({ name, color }),
    }),

    labelImage: (imageId, tagId, isPositive) => request('/tags/label', {
        method: 'POST',
        body: JSON.stringify({
            image_id: imageId,
            tag_id: tagId,
            is_positive: isPositive
        }),
    }),

    trainTag: (tagId) => request('/tags/train', {
        method: 'POST',
        body: JSON.stringify({ tag_id: tagId }),
    }),

    getTagImages: (tagId) => request(`/tags/${tagId}/images`),

    // 불확실한 이미지(샘플링) 조회 - for Workshop
    getUncertainImages: (tagId, limit = 20) => request(`/tags/uncertain/${tagId}?limit=${limit}`),

    // AI 태그 초기화
    resetTag: (tagId) => request(`/tags/${tagId}/ai`, { method: 'DELETE' }),
};
