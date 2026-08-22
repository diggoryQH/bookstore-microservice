import os
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, accuracy_score
import tensorflow as tf
from tensorflow.keras.models import Sequential, load_model
from tensorflow.keras.layers import Dense, RNN, SimpleRNN, LSTM, Bidirectional, Embedding, Dropout
from tensorflow.keras.utils import to_categorical

# Config
DATA_PATH = "data_user500.csv"
PLOTS_DIR = "plots"
os.makedirs(PLOTS_DIR, exist_ok=True)
SEQ_LENGTH = 5

ACTIONS = ["view", "click", "add_to_cart", "remove_from_cart", "purchase", "search", "wishlist", "rate"]
ACT_MAP = {act: i for i, act in enumerate(ACTIONS)}
NUM_CLASSES = len(ACTIONS)

def create_sequences(df, seq_length=5):
    sequences = []
    labels = []
    
    # Sort by time
    df = df.sort_values(by=['user_id', 'timestamp'])
    
    for _, group in df.groupby('user_id'):
        actions = group['action_encoded'].values
        if len(actions) <= seq_length:
            continue
        
        for i in range(len(actions) - seq_length):
            seq = actions[i:i+seq_length]
            label = actions[i+seq_length]
            sequences.append(seq)
            labels.append(label)
            
    return np.array(sequences), np.array(labels)

def plot_history(history, model_name):
    # Accuracy
    plt.figure(figsize=(10, 4))
    plt.subplot(1, 2, 1)
    plt.plot(history.history['accuracy'], label='Train')
    plt.plot(history.history['val_accuracy'], label='Validation')
    plt.title(f'{model_name} Accuracy')
    plt.legend()
    
    # Loss
    plt.subplot(1, 2, 2)
    plt.plot(history.history['loss'], label='Train')
    plt.plot(history.history['val_loss'], label='Validation')
    plt.title(f'{model_name} Loss')
    plt.legend()
    
    plt.tight_layout()
    plt.savefig(f"{PLOTS_DIR}/{model_name}_history.png")
    plt.close()

def main():
    print("Loading data...")
    df = pd.read_csv(DATA_PATH)
    df['action_encoded'] = df['action'].map(ACT_MAP)
    
    print("Creating sequences...")
    X, y = create_sequences(df, SEQ_LENGTH)
    
    # X shape: (samples, seq_length)
    # y shape: (samples,)
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    # y_train = to_categorical(y_train, num_classes=NUM_CLASSES)
    # y_test = to_categorical(y_test, num_classes=NUM_CLASSES)
    
    print(f"Train shapes: X={X_train.shape}, y={y_train.shape}")
    print(f"Test shapes: X={X_test.shape}, y={y_test.shape}")
    
    vocab_size = NUM_CLASSES
    
    # 1. RNN Model
    print("\nTraining SimpleRNN...")
    model_rnn = Sequential([
        Embedding(input_dim=vocab_size, output_dim=16, input_length=SEQ_LENGTH),
        SimpleRNN(32, return_sequences=False),
        Dropout(0.2),
        Dense(NUM_CLASSES, activation='softmax')
    ])
    model_rnn.compile(loss='sparse_categorical_crossentropy', optimizer='adam', metrics=['accuracy'])
    history_rnn = model_rnn.fit(X_train, y_train, epochs=20, batch_size=64, validation_split=0.2, verbose=0)
    plot_history(history_rnn, "SimpleRNN")
    score_rnn = model_rnn.evaluate(X_test, y_test, verbose=0)[1]
    print(f"SimpleRNN Test Accuracy: {score_rnn:.4f}")
    
    # 2. LSTM Model
    print("\nTraining LSTM...")
    model_lstm = Sequential([
        Embedding(input_dim=vocab_size, output_dim=16, input_length=SEQ_LENGTH),
        LSTM(32, return_sequences=False),
        Dropout(0.2),
        Dense(NUM_CLASSES, activation='softmax')
    ])
    model_lstm.compile(loss='sparse_categorical_crossentropy', optimizer='adam', metrics=['accuracy'])
    history_lstm = model_lstm.fit(X_train, y_train, epochs=20, batch_size=64, validation_split=0.2, verbose=0)
    plot_history(history_lstm, "LSTM")
    score_lstm = model_lstm.evaluate(X_test, y_test, verbose=0)[1]
    print(f"LSTM Test Accuracy: {score_lstm:.4f}")
    
    # 3. Bidirectional LSTM Model
    print("\nTraining Bidirectional LSTM...")
    model_bilstm = Sequential([
        Embedding(input_dim=vocab_size, output_dim=16, input_length=SEQ_LENGTH),
        Bidirectional(LSTM(32, return_sequences=False)),
        Dropout(0.2),
        Dense(NUM_CLASSES, activation='softmax')
    ])
    model_bilstm.compile(loss='sparse_categorical_crossentropy', optimizer='adam', metrics=['accuracy'])
    history_bilstm = model_bilstm.fit(X_train, y_train, epochs=20, batch_size=64, validation_split=0.2, verbose=0)
    plot_history(history_bilstm, "biLSTM")
    score_bilstm = model_bilstm.evaluate(X_test, y_test, verbose=0)[1]
    print(f"biLSTM Test Accuracy: {score_bilstm:.4f}")
    
    # Best Model Selection
    scores = {"SimpleRNN": score_rnn, "LSTM": score_lstm, "biLSTM": score_bilstm}
    best_name = max(scores, key=scores.get)
    best_score = scores[best_name]
    print(f"\nBest Model: {best_name} with Accuracy={best_score:.4f}")
    
    if best_name == "SimpleRNN":
        best_model = model_rnn
    elif best_name == "LSTM":
        best_model = model_lstm
    else:
        best_model = model_bilstm
        
    best_model.save("model_best.h5")
    print("Saved best model to model_best.h5")
    
    # Evaluate best on test set for report
    y_pred = best_model.predict(X_test)
    y_pred_classes = np.argmax(y_pred, axis=1)
    
    print("\nClassification Report (Best Model):")
    # Only map existing classes
    uniq_cls = np.unique(np.concatenate((y_test, y_pred_classes)))
    target_names = [ACTIONS[i] for i in uniq_cls]
    print(classification_report(y_test, y_pred_classes, target_names=target_names))

if __name__ == "__main__":
    main()
