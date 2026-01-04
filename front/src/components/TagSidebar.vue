<template>
  <div class="tag-sidebar">
    <div class="header">
      <h3>Tags</h3>
    </div>

    <div class="create-tag">
      <input v-model="newTagName" placeholder="New Tag Name" @keyup.enter="createTag" />
      <button @click="createTag">+</button>
    </div>

    <div class="tag-list">
      <div 
        v-for="tag in tags" 
        :key="tag.id"
        class="tag-item"
        :class="{ active: selectedTagId === tag.id }"
        @click="$emit('select-tag', tag)"
      >
        <span class="color-dot" :style="{ backgroundColor: tag.color }"></span>
        <span class="name">{{ tag.name }}</span>
        <div class="actions" v-if="selectedTagId === tag.id">
            <button class="icon-btn filter-btn" title="Filter Images" @click.stop="$emit('filter-tag', tag)">🔍</button>
            <button class="icon-btn workshop-btn" title="Workshop" @click.stop="$router.push(`/workshop/${tag.id}`)">🔨</button>
            <button class="icon-btn reset-btn" title="Reset AI Tags" @click.stop="$emit('reset-tag', tag)">↺</button>
            <button class="text-btn train-btn" @click.stop="$emit('train-tag', tag)">Train</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import { tagApi } from '@/api/tagApi';

const props = defineProps({
  selectedTagId: Number
});

const emit = defineEmits(['select-tag', 'train-tag', 'filter-tag', 'reset-tag']);

const tags = ref([]);
const newTagName = ref('');

const loadTags = async () => {
  tags.value = await tagApi.getTags();
};

const createTag = async () => {
  if (!newTagName.value.trim()) return;
  try {
    await tagApi.createTag(newTagName.value);
    newTagName.value = '';
    await loadTags();
  } catch (e) {
    alert(e.message);
  }
};

onMounted(() => {
  loadTags();
});
</script>

<style scoped lang="scss">
.tag-sidebar {
  width: 250px;
  background: #252525;
  border-right: 1px solid #444;
  display: flex;
  flex-direction: column;
  color: #eee;
}

.header {
  padding: 10px;
  border-bottom: 1px solid #333;
}

.create-tag {
  padding: 10px;
  display: flex;
  gap: 5px;
  
  input {
    flex: 1;
    background: #333;
    border: 1px solid #555;
    color: white;
    padding: 4px 8px;
    border-radius: 4px;
  }
  
  button {
    background: #42b983;
    border: none;
    color: white;
    cursor: pointer;
    border-radius: 4px;
    width: 24px;
  }
}

.tag-list {
  flex: 1;
  overflow-y: auto;
}

.tag-item {
  padding: 10px;
  cursor: pointer;
  display: flex;
  align-items: center;
  gap: 8px;
  transition: background 0.2s;
  
  &:hover {
    background: #333;
  }
  
  &.active {
    background: #2c3e50;
    border-left: 3px solid #42b983;
  }
  
  .color-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
  }
  
  .name {
    flex: 1;
  }

  .actions {
      display: flex;
      gap: 3px;
      margin-left: 5px;
  }

  button {
    border: none;
    color: white;
    font-size: 11px;
    border-radius: 4px;
    cursor: pointer;
    transition: opacity 0.2s;
    
    &:hover { opacity: 0.8; }
  }

  .icon-btn {
      padding: 2px 5px;
      font-size: 12px;
      background: #444; 
  }
  
  .text-btn {
      padding: 3px 6px;
      font-weight: bold;
  }
  
  .filter-btn { background: #e67e22; }
  .workshop-btn { background: #9b59b6; }
  .reset-btn { background: #e74c3c; }
  .train-btn { background: #3498db; }
}
</style>
