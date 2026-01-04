<template>
  <div class="library-view">
    <TagSidebar 
      :selectedTagId="activeTag?.id" 
      @select-tag="onSelectTag" 
      @train-tag="trainTag"
      @filter-tag="handleFilterTag"
      @reset-tag="handleResetTag"
    />
    
    <div class="main-area">
      <div class="toolbar">
        <h2>Library ({{ totalCount }} items)</h2>
        <div v-if="activeTag" class="active-tag-indicator">
          Tagging: <span :style="{ color: activeTag.color }">{{ activeTag.name }}</span>
          <br>
          <small>(Left Click: Positive, Right Click: Negative)</small>
        </div>
        
        <div class="spacer"></div>
        
        <div class="actions">
            <button v-if="isFiltered" @click="reloadAll" class="reset-filter-btn">
                ✕ Clear Filter
            </button>
            <button @click="selectAndScan" :disabled="isScanning">
                {{ isScanning ? 'Scanning...' : '+ Import Folder' }}
            </button>
            <button @click="loadImages" :disabled="loading">Refresh</button>
        </div>
        
        <div class="zoom-control">
          <span>Zoom:</span>
          <input type="range" min="100" max="400" step="50" v-model.number="minItemSize" />
        </div>
      </div>
      
      <div class="grid-area">
        <VirtualGrid 
          :items="images" 
          :minItemSize="minItemSize"
          :loading="loading"
          :tagStatusMap="tagStatusMap"
          @item-click="onItemClick"
          @item-right-click="onItemRightClick"
          @selection-change="onSelectionChange"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue';
import VirtualGrid from '@/components/common/VirtualGrid.vue';
import TagSidebar from '@/components/TagSidebar.vue';
import { imageApi } from '@/api/imageApi';
import { tagApi } from '@/api/tagApi';
import { libraryApi } from '@/api/libraryApi';

const images = ref([]);
const allLoadedImages = ref([]); // Cache for full list
const loading = ref(false);
const isScanning = ref(false);
const totalCount = ref(0);
const minItemSize = ref(150);
const isFiltered = ref(false);

const activeTag = ref(null);
const tagStatusMap = ref({}); // { imageId: { status, confidence } }

const selectAndScan = async () => {
    if (!window.electronAPI) {
        alert("Electron API functionality is only available in the desktop app.");
        return;
    }
    const path = await window.electronAPI.selectFolder();
    if (path) {
        await startScan(path);
    }
};

const startScan = async (path) => {
    isScanning.value = true;
    try {
        const result = await libraryApi.scanDirectory(path);
        alert(`Scan Completed! Added ${result.details.added} images.`);
        await loadImages();
    } catch (e) {
        console.error(e);
        alert("Scan Failed: " + e.message);
    } finally {
        isScanning.value = false;
    }
};

const loadImages = async () => {
  if (loading.value) return;
  loading.value = true;
  try {
    const all = await imageApi.getImages(0, 10000); 
    images.value = all || [];
    allLoadedImages.value = all || []; // Update cache
    totalCount.value = all ? all.length : 0;
    isFiltered.value = false;
    
    // If active tag, reload its statuses too
    if (activeTag.value) {
        await loadTagStatuses(activeTag.value.id);
    }
  } catch (e) {
    console.error(e);
    alert("Failed to load images");
  } finally {
    loading.value = false;
  }
};

const loadTagStatuses = async (tagId) => {
    try {
        const taggedImages = await tagApi.getTagImages(tagId);
        const map = {};
        taggedImages.forEach(t => {
            let status = 'ai';
            if (t.source === 'MANUAL') status = 'positive';
            if (t.source === 'MANUAL_NEG') status = 'negative';
            if (t.source === 'AI') status = 'ai';
            
            map[t.image_id] = {
                status: status,
                confidence: t.confidence
            };
        });
        tagStatusMap.value = map;
    } catch (e) {
        console.error("Failed to load tag statuses", e);
    }
}

const onSelectTag = async (tag) => {
    if (activeTag.value?.id === tag.id) {
        activeTag.value = null; // deselect
        tagStatusMap.value = {};
    } else {
        activeTag.value = tag;
        await loadTagStatuses(tag.id);
    }
}

const handleFilterTag = async (tag) => {
    isFiltered.value = true;
    loading.value = true;
    try {
        if (allLoadedImages.value.length === 0) await loadImages();
        
        // Filter local cache: images that have this tag (in any valid form)
        // Backend returns tag info nested in image object
        const filtered = allLoadedImages.value.filter(img => {
            return img.tags && img.tags.some(t => t.tag.id === tag.id);
        });
        
        images.value = filtered;
        totalCount.value = filtered.length; 
        // alert(`Filtered ${filtered.length} images for tag "${tag.name}"`);
        
    } catch(e) {
        console.error(e);
        alert("Filter failed");
    } finally {
        loading.value = false;
    }
}

const reloadAll = async () => {
    isFiltered.value = false;
    images.value = allLoadedImages.value;
    totalCount.value = images.value.length;
}

const handleResetTag = async (tag) => {
    if(!confirm(`Reset AI tags for "${tag.name}"? This cannot be undone.`)) return;
    try {
        await tagApi.resetTag(tag.id);
        alert("AI Tags Reset.");
        // Refresh statuses map AND refresh current image list to remove badges
        await loadTagStatuses(tag.id); 
        await loadImages();
    } catch(e) {
        alert("Reset failed: " + e.message);
    }
}

const trainTag = async (tag) => {
    if (!confirm(`Train AI for "${tag.name}"?`)) return;
    try {
        const result = await tagApi.trainTag(tag.id);
        if (result.status === "trained") {
            alert(`Training Complete!\nAccuracy: ${result.accuracy.toFixed(2)}\nUpdated: ${result.updated_images} images`);
            await loadTagStatuses(tag.id);
        } else if (result.status === "not_enough_data") {
            alert(`Not enough data to train.\nPositive: ${result.pos}\nNegative: ${result.neg}\n\nPlease label at least 1 positive and 1 negative image.`);
        } else {
            alert(`Training result: ${result.status}`);
        }
    } catch(e) {
        alert("Training Failed: " + e.message);
    }
}

const onItemClick = async (image) => {
    if (activeTag.value) {
        // Tagging Mode: Positive
        await updateLabel(image.id, true);
    }
}

const onItemRightClick = async (image) => {
     if (activeTag.value) {
        // Tagging Mode: Negative
        await updateLabel(image.id, false);
    }
}

const updateLabel = async (imageId, isPositive) => {
    if (!activeTag.value) return;
    
    // Optimistic UI Update
    const newStatusStr = isPositive ? 'positive' : 'negative';

    tagStatusMap.value = {
        ...tagStatusMap.value,
        [imageId]: { status: newStatusStr, confidence: 1.0 }
    };

    try {
        await tagApi.labelImage(imageId, activeTag.value.id, isPositive);
    } catch (e) {
        console.error(e);
    }
}

const onSelectionChange = (selectedIds) => {
  // console.log("Selected:", selectedIds);
};

onMounted(() => {
  loadImages();
});
</script>

<style scoped>
.library-view {
  display: flex;
  height: 100vh;
  box-sizing: border-box;
}

.main-area {
    flex: 1;
    display: flex;
    flex-direction: column;
    overflow: hidden;
}

.toolbar {
  padding: 10px;
  background: #333;
  color: white;
  display: flex;
  gap: 15px;
  align-items: center;
  border-bottom: 1px solid #444;
}

.spacer {
    flex: 1;
}

.reset-filter-btn {
    background: #e74c3c;
    color: white;
    border: none;
    padding: 6px 12px;
    border-radius: 4px;
    cursor: pointer;
    margin-right: 10px;
}

.active-tag-indicator {
    background: rgba(0,0,0,0.3);
    padding: 5px 10px;
    border-radius: 4px;
    font-size: 0.9em;
    border: 1px solid #555;
    line-height: 1.2;
}

.zoom-control {
    display: flex;
    align-items: center;
    gap: 5px;
}

.grid-area {
  flex: 1;
  overflow: hidden; 
  background: #1e1e1e;
}
</style>
