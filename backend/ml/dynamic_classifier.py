import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.exceptions import NotFittedError

class DynamicClassifier:
    def __init__(self):
        # CLIP features are normalized, so we can use Logistic Regression effectively.
        # warm_start=True allows incremental learning if we wanted, but for Active Learning 
        # with small datasets, retraining from scratch is usually fast enough and more stable.
        self.model = LogisticRegression(class_weight='balanced', C=1.0, solver='lbfgs', max_iter=1000)
        self.is_fitted = False

    def train(self, X_pos, X_neg):
        """
        Train the classifier with positive and negative samples.
        X_pos: list or np.array of shape (n_pos, feature_dim)
        X_neg: list or np.array of shape (n_neg, feature_dim)
        """
        if len(X_pos) == 0 or len(X_neg) == 0:
            raise ValueError("Need both positive and negative samples to train.")

        X = np.vstack([X_pos, X_neg])
        y = np.hstack([np.ones(len(X_pos)), np.zeros(len(X_neg))])

        self.model.fit(X, y)
        self.is_fitted = True
        return self.model.score(X, y)

    def predict_proba(self, X):
        """
        Predict probability of being positive for new samples X.
        Returns array of shape (n_samples,) with probability of class 1.
        """
        if not self.is_fitted:
            raise NotFittedError("Model is not trained yet.")
        
        # return prob of class 1
        return self.model.predict_proba(X)[:, 1]

    def predict(self, X, threshold=0.5):
        if not self.is_fitted:
            raise NotFittedError("Model is not trained yet.")
        
        probs = self.predict_proba(X)
        return (probs >= threshold).astype(int)
