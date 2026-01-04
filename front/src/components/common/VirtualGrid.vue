<template>
  <div class="virtual-grid-container" ref="container">
    <RecycleScroller
      v-if="containerWidth > 0"
      class="scroller"
      :items="chunkedRows"
      :item-size="minItemSize"
      key-field="id"
      v-slot="{ item: row }"
    >
      <div class="grid-row" 
        :style="{ 
          height: `${minItemSize}px`,
          width: '100%' 
        }"
      >
        <div 
          v-for="image in row.images" 
          :key="image.id" 
          class="grid-item"
          :style="{ 
            width: `${minItemSize}px`, 
            height: `${minItemSize}px`,
            padding: `${gap / 2}px`
          }"
        >
          <ImageCard 
            :image="image" 
            :isSelected="selectedIds.has(image.id)"
            :tagStatus="tagStatusMap[image.id]?.status"
            :confidence="tagStatusMap[image.id]?.confidence"
            @toggle-select="toggleSelect"
            @right-click="onRightClick"
          />
        </div>
      </div>
    </RecycleScroller>
    
    <div v-if="loading" class="loading-spinner">Loading...</div>
  </div>
</template>

<script setup>
import { computed, ref, onMounted, onUnmounted, watch } from 'vue';
import { RecycleScroller } from 'vue-virtual-scroller';
import 'vue-virtual-scroller/dist/vue-virtual-scroller.css';
import ImageCard from './ImageCard.vue';

const props = defineProps({
  items: {
    type: Array,
    required: true
  },
  minItemSize: {
    type: Number,
    default: 150
  },
  gap: {
    type: Number,
    default: 10
  },
  loading: {
    type: Boolean,
    default: false
  },
  // Map of imageId -> { status: 'positive'|'negative'|'ai', confidence: number }
  tagStatusMap: {
    type: Object,
    default: () => ({})
  }
});

const emit = defineEmits(['load-more', 'selection-change', 'item-click', 'item-right-click']);
const selectedIds = ref(new Set());
const container = ref(null);
const containerWidth = ref(0);

// 고정 크기(minItemSize)를 유지하며, 화면 너비에 들어갈 수 있는 최대 열 개수 계산
const dynamicColumns = computed(() => {
  if (containerWidth.value <= 0) return 1;
  // 스크롤바 안전 마진 포함 (30px)
  const availableWidth = containerWidth.value - 30;
  const cols = Math.floor(availableWidth / props.minItemSize);
  return Math.max(1, cols);
});

// 아이템을 행(Row) 단위로 묶음
const chunkedRows = computed(() => {
  const rows = [];
  const cols = dynamicColumns.value;
  const total = props.items.length;
  
  for (let i = 0; i < total; i += cols) {
    rows.push({
      id: `row-${i}`, // Unique ID for virtual scroller
      images: props.items.slice(i, i + cols)
    });
  }
  return rows;
});

const toggleSelect = (image) => {
  // If parent wants to handle click entirely (e.g. tagging mode), we emit item-click
  // But we still want selection logic to work if not in tagging mode?
  // Let's emit a generic item-click and let parent decide if they want to use internal selection
  emit('item-click', image);
  
  // Default selection logic (can be ignored by parent if they don't bind selection-change or if they handle visual selection differently)
  if (selectedIds.value.has(image.id)) {
    selectedIds.value.delete(image.id);
  } else {
    selectedIds.value.add(image.id);
  }
  emit('selection-change', Array.from(selectedIds.value));
}

const onRightClick = (image) => {
    emit('item-right-click', image);
}

let resizeObserver;

onMounted(() => {
  if (container.value) {
    resizeObserver = new ResizeObserver(entries => {
      for (let entry of entries) {
        // contentBoxSize가 더 정확할 수 있으나 호환성을 위해 contentRect 사용
        containerWidth.value = entry.contentRect.width;
      }
    });
    resizeObserver.observe(container.value);
  }
});

onUnmounted(() => {
  if (resizeObserver) {
    resizeObserver.disconnect();
  }
});
</script>

<style scoped lang="scss">
.virtual-grid-container {
  height: 100%;
  width: 100%;
  overflow: hidden; 
  
  .scroller {
    height: 100%;
    
    &::-webkit-scrollbar {
      width: 10px;
    }
    &::-webkit-scrollbar-thumb {
      background: #555;
      border-radius: 5px;
    }
  }

  .grid-row {
      display: flex;
      justify-content: flex-start; /* 왼쪽 정렬 */
      margin: 0;
  }
    
  .grid-item {
    box-sizing: border-box;
    display: block; 
    flex-shrink: 0;
  }
  
  .loading-spinner {
    position: absolute;
    bottom: 20px;
    left: 50%;
    transform: translateX(-50%);
    background: rgba(0,0,0,0.7);
    color: white;
    padding: 8px 16px;
    border-radius: 20px;
    pointer-events: none;
  }
}
</style>
