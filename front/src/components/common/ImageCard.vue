<template>
  <div 
    class="image-card" 
    :class="{ 
      selected: isSelected,
      positive: tagStatus === 'positive',
      negative: tagStatus === 'negative',
      ai: tagStatus === 'ai'
    }"
    @click="$emit('toggle-select', image)"
    @contextmenu.prevent="$emit('right-click', image)"
  >
    <div class="image-wrapper">
      <img 
        :src="thumbnailUrl" 
        loading="lazy" 
        @error="handleError"
        alt="thumbnail"
      />
      <!-- Overlay for confidence/status -->
      <div v-if="confidence" class="confidence-badge">
        {{ Math.round(confidence * 100) }}%
      </div>
    </div>
    <div class="info">
      <div class="tags-container" v-if="image.tags && image.tags.length > 0">
        <span 
          v-for="t in image.tags" 
          :key="t.tag.id" 
          class="tag-badge"
          :class="{ 'is-ai': t.source === 'ai' }"
          :style="{ backgroundColor: t.tag.color }"
        >
          {{ t.tag.name }} <small v-if="t.source === 'ai'">{{ Math.round(t.confidence * 100) }}%</small>
        </span>
      </div>
      <div v-else class="id-badge">#{{ image.id }}</div>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue';
import { imageApi } from '@/api/imageApi';

const props = defineProps({
  image: {
    type: [Object, Number], // Allow Number for temp ID cases
    required: true
  },
  isSelected: {
    type: Boolean,
    default: false
  },
  tagStatus: {
    type: String, // 'positive', 'negative', 'ai', null
    default: null
  },
  confidence: {
    type: Number,
    default: null
  }
});

const emit = defineEmits(['toggle-select', 'right-click']);

const thumbnailUrl = computed(() => {
  if (props.image && props.image.thumbnail_path) {
    return imageApi.getThumbnailUrl(props.image.id);
  }
  return '/placeholder.png'; // fallback
});

const handleError = (e) => {
  // Use data URI to avoid external network dependencies and errors
  e.target.src = 'data:image/svg+xml;charset=UTF-8,%3Csvg%20width%3D%22150%22%20height%3D%22150%22%20xmlns%3D%22http%3A%2F%2Fwww.w3.org%2F2000%2Fsvg%22%3E%3Crect%20width%3D%22150%22%20height%3D%22150%22%20fill%3D%22%23333%22%2F%3E%3Ctext%20x%3D%2250%25%22%20y%3D%2250%25%22%20dominant-baseline%3D%22middle%22%20text-anchor%3D%22middle%22%20fill%3D%22%23888%22%20font-family%3D%22sans-serif%22%3ENo%20Image%3C%2Ftext%3E%3C%2Fsvg%3E';
}
</script>

<style scoped lang="scss">
.image-card {
  position: relative;
  width: 100%;
  height: 100%;
  border-radius: 8px;
  overflow: hidden;
  background: #2a2a2a;
  cursor: pointer;
  border: 2px solid transparent;
  
  &:hover {
    border-color: #666;
    
    .image-wrapper img {
      transform: scale(1.1);
    }
  }

  &.selected {
    border-color: #3498db; /* Selection is Blue */
    box-shadow: 0 0 0 2px rgba(52, 152, 219, 0.3);
  }

  &.positive {
    border-color: #42b983; /* Green */
    box-shadow: 0 0 0 3px rgba(66, 185, 131, 0.5);
    
    &::after {
        content: '✓';
        position: absolute;
        top: 5px;
        right: 5px;
        background: #42b983;
        color: white;
        width: 20px;
        height: 20px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 12px;
        z-index: 10;
        pointer-events: none;
    }
  }

  &.negative {
    border-color: #e74c3c; /* Red */
    border-width: 2px;
    opacity: 0.6;
    
     &::after {
        content: '✕';
        position: absolute;
        top: 5px;
        right: 5px;
        background: #e74c3c;
        color: white;
        width: 20px;
        height: 20px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 12px;
        z-index: 10;
        pointer-events: none;
    }
  }

  &.ai {
    border-color: #9b59b6; /* Purple */
    box-shadow: 0 0 0 2px rgba(155, 89, 182, 0.3);
  }
  
  .confidence-badge {
    position: absolute;
    top: 5px;
    left: 5px;
    background: rgba(0,0,0,0.7);
    color: #fff;
    padding: 2px 4px;
    border-radius: 4px;
    font-size: 10px;
    font-weight: bold;
    z-index: 5;
    pointer-events: none;
  }

  .image-wrapper {
    width: 100%;
    height: 100%;
    overflow: hidden;
    display: flex; 
    align-items: center;
    justify-content: center;
    background: #000;
    
    img {
      width: 100%;
      height: 100%;
      object-fit: cover; 
      transition: transform 0.2s ease;
      will-change: transform;
    }
  }

  .info {
    position: absolute;
    bottom: 0;
    left: 0;
    right: 0;
    padding: 6px;
    background: linear-gradient(to top, rgba(0,0,0,0.9) 0%, rgba(0,0,0,0.6) 70%, transparent 100%);
    color: white;
    font-size: 10px;
    display: flex;
    flex-direction: column;
    justify-content: flex-end;
    
    .id-badge {
      background: rgba(0,0,0,0.5);
      padding: 2px 4px;
      border-radius: 4px;
      font-family: monospace;
      align-self: flex-start;
    }

    .tags-container {
      display: flex;
      flex-wrap: wrap;
      gap: 3px;
      max-height: 40px;
      overflow: hidden;
      
      .tag-badge {
        padding: 2px 5px;
        border-radius: 4px;
        font-size: 9px;
        font-weight: 600;
        text-shadow: 0 1px 2px rgba(0,0,0,0.5);
        display: flex;
        align-items: center;
        gap: 2px;
        
        &.is-ai {
           opacity: 0.9;
           border: 1px solid rgba(255,255,255,0.3);
           
           small {
             font-size: 0.8em;
             opacity: 0.8;
             margin-left: 2px;
           }
        }
      }
    }
  }
}
</style>
