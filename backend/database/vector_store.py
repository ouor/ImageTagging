import numpy as np
import os
from backend.core.config import settings

class VectorStore:
    def __init__(self):
        self._vectors = None
        self._path = settings.VECTOR_PATH
        self.load()

    def load(self):
        if os.path.exists(self._path):
            try:
                self._vectors = np.load(self._path)
                print(f"Loaded {len(self._vectors)} vectors from {self._path}")
            except Exception as e:
                print(f"Error loading vectors: {e}")
                self._vectors = None
        else:
            self._vectors = None

    def save(self):
        if self._vectors is not None:
            np.save(self._path, self._vectors)

    def add(self, new_vectors: np.ndarray):
        if self._vectors is None:
            self._vectors = new_vectors
        else:
            self._vectors = np.vstack([self._vectors, new_vectors])
        self.save() # Auto save on add
        return len(self._vectors) - len(new_vectors) # Return start index

    def get_count(self):
        return len(self._vectors) if self._vectors is not None else 0

    @property
    def vectors(self):
        return self._vectors

    def get_vectors(self, indices):
        """Returns vectors for the given list of indices."""
        if self._vectors is None:
            return np.array([])
        
        # Valid indices only
        valid_indices = [i for i in indices if 0 <= i < len(self._vectors)]
        if not valid_indices:
             return np.array([])
        
        return self._vectors[valid_indices]

vector_store = VectorStore()
