import { request } from './client';

export const imageApi = {
    // 이미지 목록 조회 (페이징) - Default limit increased (backend supports unlimited)
    getImages: (skip = 0, limit = 10000) => request(`/images/?skip=${skip}&limit=${limit}`),

    // 썸네일 URL 생성 헬퍼
    getThumbnailUrl: (imgId) => `http://127.0.0.1:8000/static/thumb_${imgId}.jpg`
};
