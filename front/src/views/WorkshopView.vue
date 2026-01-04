<template>
  <div class="workshop-view">
    <header class="workshop-header">
      <button @click="$router.back()" class="back-btn">← Back</button>
      <div v-if="currentTag" class="tag-info">
        <span class="tag-badge" :style="{ backgroundColor: currentTag.color }">
          {{ currentTag.name }}
        </span>
        <span class="subtitle">Active Learning Workshop</span>
      </div>
      <div class="actions">
        <button @click="trainLoop" class="train-btn" :disabled="isTraining">
          {{ isTraining ? 'Training...' : 'Retrain Model' }}
        </button>
        <button @click="loadCandidates" class="refresh-btn">⟳ Refresh Candidates</button>
      </div>
    </header>

    <div class="columns-container">
      <!-- 1. Negative Drop Zone -->
      <div 
        class="column negative-zone"
        @dragover.prevent
        @drop="handleDrop($event, false)"
      >
        <h3>Negative (Right Click)</h3>
        <div class="zone-hint">Drop here to exclude</div>
        <div class="dropped-history">
          <div v-for="img in recentNegatives" :key="img.id" class="mini-thumb">
            <img :src="getThumb(img)" />
          </div>
        </div>
      </div>

      <!-- 2. Candidates (Draggable Source) -->
      <div class="column candidates-zone">
        <h3>Candidates (Uncertainty Sampling)</h3>
        <p class="instruction">Drag images left or right to label them.</p>
        
        <div v-if="loading" class="loading">Loading candidates...</div>
        <div v-else-if="candidates.length === 0" class="empty-state">
          No uncertain samples found.<br>
          Try retraining or adding more images.
        </div>
        
        <div class="cards-grid">
          <div 
            v-for="image in candidates" 
            :key="image.id"
            class="draggable-card-wrapper"
            draggable="true"
            @dragstart="handleDragStart($event, image)"
          >
            <ImageCard :image="image" :confidence="getConfidence(image)" />
          </div>
        </div>
      </div>

      <!-- 3. Positive Drop Zone -->
      <div 
        class="column positive-zone"
        @dragover.prevent
        @drop="handleDrop($event, true)"
      >
        <h3>Positive (Matches)</h3>
        <div class="zone-hint">Drop here to confirm</div>
        <div class="dropped-history">
          <div v-for="img in recentPositives" :key="img.id" class="mini-thumb">
            <img :src="getThumb(img)" />
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { tagApi } from '@/api/tagApi';
import { imageApi } from '@/api/imageApi';
import ImageCard from '@/components/common/ImageCard.vue';

const route = useRoute();
const router = useRouter();
const tagId = parseInt(route.params.tagId);

const currentTag = ref(null);
const candidates = ref([]);
const loading = ref(false);
const isTraining = ref(false);

const recentPositives = ref([]);
const recentNegatives = ref([]);

// Mapping for confidence display
const getConfidence = (image) => {
  // Find confidence for this tag if exists
  const tagInfo = image.tags.find(t => t.tag.id === tagId);
  return tagInfo ? tagInfo.confidence : null;
};
const getThumb = (img) => imageApi.getThumbnailUrl(img.id);

onMounted(async () => {
  await loadTagInfo();
  await loadCandidates();
});

const loadTagInfo = async () => {
  try {
    const tags = await tagApi.getTags();
    currentTag.value = tags.find(t => t.id === tagId);
  } catch (e) {
    console.error(e);
  }
};

const loadCandidates = async () => {
  loading.value = true;
  candidates.value = [];
  try {
    // Determine limit based on screen size? Fixed 20 for now
    const res = await tagApi.getUncertainImages(tagId, 20);
    candidates.value = res;
  } catch (e) {
    console.error("Failed to load uncertain samples", e);
  } finally {
    loading.value = false;
  }
};

// --- Drag & Drop Logic ---
const handleDragStart = (e, image) => {
  e.dataTransfer.effectAllowed = 'move';
  // Standard format or custom JSON
  e.dataTransfer.setData('application/json', JSON.stringify(image));
  // Could also set drag image
};

const handleDrop = async (e, isPositive) => {
  const data = e.dataTransfer.getData('application/json');
  if (!data) return;
  
  const image = JSON.parse(data);
  
  // Optimistic UI update
  candidates.value = candidates.value.filter(c => c.id !== image.id);
  
  if (isPositive) {
    recentPositives.value.unshift(image);
    if (recentPositives.value.length > 5) recentPositives.value.pop();
  } else {
    recentNegatives.value.unshift(image);
    if (recentNegatives.value.length > 5) recentPositives.value.pop();
  }

  // API Call
  try {
    await tagApi.labelImage(image.id, tagId, isPositive);
    
    // Auto-refill if empty?
    if (candidates.value.length < 5) {
        // Debounce refill or just wait for user to click refresh?
        // Let's not auto-refresh too aggressively to avoid shifting layout
    }
  } catch (err) {
    console.error(err);
    alert("Labeling failed");
    // Revert logic would go here
  }
};

const trainLoop = async () => {
  if (isTraining.value) return;
  if (!confirm("Retrain model with new labels?")) return;
  
  isTraining.value = true;
  try {
    const res = await tagApi.trainTag(tagId);
    alert(`Training Complete! Accuracy: ${res.accuracy ? res.accuracy.toFixed(2) : 'N/A'}`);
    // After training, uncertain samples change, so reload!
    await loadCandidates();
  } catch (e) {
    alert("Train failed: " + e.message);
  } finally {
    isTraining.value = false;
  }
};
</script>

<style scoped lang="scss">
.workshop-view {
  display: flex;
  flex-direction: column;
  height: 100vh;
  background: #1e1e1e;
  color: #fff;
}

.workshop-header {
  padding: 10px 20px;
  background: #252526;
  border-bottom: 1px solid #333;
  display: flex;
  align-items: center;
  justify-content: space-between;

  .subtitle {
    margin-left: 10px;
    font-size: 0.9em;
    color: #888;
  }
  
  .tag-badge {
    padding: 4px 8px;
    border-radius: 4px;
    font-weight: bold;
    color: #fff;
    text-shadow: 0 1px 2px rgba(0,0,0,0.5);
  }
  
  .actions button {
    margin-left: 10px;
    padding: 6px 12px;
    border: none;
    border-radius: 4px;
    cursor: pointer;
    font-weight: bold;
    
    &.train-btn { background: #9b59b6; color: white; }
    &.refresh-btn { background: #444; color: white; }
    &:hover { filter: brightness(1.2); }
    &:disabled { opacity: 0.5; cursor: not-allowed; }
  }
}

.columns-container {
  flex: 1;
  display: flex;
  overflow: hidden;
  padding: 10px;
  gap: 10px;
}

.column {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #2a2a2a;
  border-radius: 8px;
  padding: 10px;
  border: 2px dashed transparent;
  transition: all 0.2s;
  
  h3 {
    text-align: center;
    margin: 10px 0;
    font-size: 1.1em;
  }
  
  .zone-hint {
    text-align: center;
    color: #666;
    margin-bottom: 20px;
    font-style: italic;
  }
  
  &.negative-zone {
    border-color: rgba(231, 76, 60, 0.3);
    background: rgba(231, 76, 60, 0.05);
    &:hover { border-color: #e74c3c; background: rgba(231, 76, 60, 0.1); }
  }
  
  &.positive-zone {
    border-color: rgba(66, 185, 131, 0.3);
    background: rgba(66, 185, 131, 0.05);
    &:hover { border-color: #42b983; background: rgba(66, 185, 131, 0.1); }
  }
  
  &.candidates-zone {
    flex: 2; // Wider for main content
    background: transparent;
    border: none;
    overflow-y: auto;
    
    .instruction {
       text-align: center;
       color: #888;
       margin-bottom: 15px;
    }
  }
}

.cards-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  justify-content: center;
  
  .draggable-card-wrapper {
    width: 150px;
    height: 150px;
    cursor: grab;
    
    &:active { cursor: grabbing; }
  }
}

.dropped-history {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  opacity: 0.6;
  
  .mini-thumb {
    width: 60px;
    height: 60px;
    border-radius: 4px;
    overflow: hidden;
    
    img { width: 100%; height: 100%; object-fit: cover; }
  }
}

.loading, .empty-state {
  text-align: center;
  margin-top: 50px;
  color: #888;
  font-size: 1.1em;
}
</style>
