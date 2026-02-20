# =============================================================================
# Simple Linear Regression with TensorFlow
# =============================================================================
# Linear regression finds the best-fit straight line through data points.
# The goal: given an input X, predict an output Y using the equation:
#   Y = (weight * X) + bias
# TensorFlow will learn the "weight" and "bias" values automatically.
# =============================================================================

import numpy as np
import tensorflow as tf
import matplotlib.pyplot as plt

# =============================================================================
# SECTION 1: Generate Training Data
# =============================================================================
# We create fake data that follows a known line so we can verify the model
# learns the correct relationship.
#
# np.random.seed() makes the random numbers the same every time you run this,
# so your results are reproducible.
# =============================================================================

np.random.seed(42)

# Create 100 evenly spaced X values between 0 and 10
X = np.linspace(0, 10, 100).astype(np.float32)

# Create Y values using a known formula: Y = 2*X + 1, plus a little noise.
# The noise (random variation) makes the data look more realistic.
# In a real dataset, we wouldn't know the formula ahead of time.
TRUE_WEIGHT = 2.0
TRUE_BIAS = 1.0
noise = np.random.normal(loc=0, scale=1.0, size=X.shape).astype(np.float32)
Y = TRUE_WEIGHT * X + TRUE_BIAS + noise

print(f"Data created: {len(X)} samples")
print(f"True relationship: Y = {TRUE_WEIGHT} * X + {TRUE_BIAS}")

# =============================================================================
# SECTION 2: Define the Model Parameters
# =============================================================================
# In TensorFlow, a "Variable" is a value the model is allowed to change
# (learn) during training. We start both weight and bias at 0.0.
#
# tf.Variable(initial_value) — creates a learnable parameter.
# =============================================================================

weight = tf.Variable(0.0, name="weight")  # Slope of the line (starts at 0)
bias   = tf.Variable(0.0, name="bias")    # Y-intercept of the line (starts at 0)

# =============================================================================
# SECTION 3: Define How Predictions Are Made
# =============================================================================
# This function takes an input X and returns the model's predicted Y.
# It uses the current values of "weight" and "bias".
# =============================================================================

def predict(x):
    # Simple linear equation: Y = weight * X + bias
    return weight * x + bias

# =============================================================================
# SECTION 4: Define the Loss Function
# =============================================================================
# The loss (also called error or cost) measures how wrong the model's
# predictions are. We use Mean Squared Error (MSE):
#
#   MSE = average of (predicted - actual)^2
#
# A lower loss means the model's predictions are closer to the true values.
# =============================================================================

def loss_fn(x, y_true):
    y_pred = predict(x)
    # tf.reduce_mean computes the average of all values in a tensor
    return tf.reduce_mean(tf.square(y_pred - y_true))

# =============================================================================
# SECTION 5: Choose an Optimizer
# =============================================================================
# An optimizer is an algorithm that adjusts the model's parameters (weight
# and bias) to reduce the loss after each training step.
#
# SGD (Stochastic Gradient Descent) is one of the simplest optimizers.
# "learning_rate" controls how big each adjustment step is.
#   - Too large: the model overshoots and never converges.
#   - Too small: training takes forever.
# A value of 0.01 is a common starting point.
# =============================================================================

optimizer = tf.optimizers.SGD(learning_rate=0.01)

# =============================================================================
# SECTION 6: Train the Model
# =============================================================================
# Training is a loop where we:
#   1. Make predictions with the current weight and bias.
#   2. Calculate the loss (how wrong we were).
#   3. Compute gradients — the direction to nudge weight and bias to reduce loss.
#   4. Apply those nudges via the optimizer.
#   5. Repeat for many iterations (called "epochs").
# =============================================================================

EPOCHS = 200        # Number of times we loop over the entire dataset
loss_history = []   # We'll record the loss each epoch to plot it later

for epoch in range(EPOCHS):

    # tf.GradientTape records operations so TensorFlow can compute gradients.
    # Gradients tell us how much changing each variable affects the loss.
    with tf.GradientTape() as tape:
        current_loss = loss_fn(X, Y)

    # Compute the gradient of the loss with respect to [weight, bias]
    gradients = tape.gradient(current_loss, [weight, bias])

    # Apply the gradients: the optimizer updates weight and bias automatically
    optimizer.apply_gradients(zip(gradients, [weight, bias]))

    # Save the loss value for this epoch (convert tensor to a plain Python float)
    loss_history.append(current_loss.numpy())

    # Print progress every 20 epochs so we can watch the model improve
    if (epoch + 1) % 20 == 0:
        print(f"Epoch {epoch + 1:3d}/{EPOCHS} — "
              f"Loss: {current_loss.numpy():.4f} | "
              f"weight: {weight.numpy():.4f}, bias: {bias.numpy():.4f}")

# =============================================================================
# SECTION 7: Evaluate the Results
# =============================================================================
# After training, we compare the learned parameters to the true values we
# used when creating the data. A good model should be very close to:
#   weight ≈ 2.0, bias ≈ 1.0
# =============================================================================

print("\n--- Training Complete ---")
print(f"True  values  → weight: {TRUE_WEIGHT}, bias: {TRUE_BIAS}")
print(f"Learned values → weight: {weight.numpy():.4f}, bias: {bias.numpy():.4f}")
print(f"Final loss: {loss_history[-1]:.4f}")

# =============================================================================
# SECTION 8: Plot the Results
# =============================================================================
# We create two side-by-side charts:
#   Left:  The raw data points plus the line the model learned.
#   Right: How the loss decreased over training (called a "loss curve").
#          A steadily falling curve means training worked correctly.
# =============================================================================

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))

# --- Left chart: Data vs. learned line ---
ax1.scatter(X, Y, alpha=0.4, label="Training data", color="steelblue", s=15)
ax1.plot(X, predict(X).numpy(), color="tomato", linewidth=2,
         label=f"Learned line: Y = {weight.numpy():.2f}X + {bias.numpy():.2f}")
ax1.set_xlabel("X")
ax1.set_ylabel("Y")
ax1.set_title("Linear Regression Fit")
ax1.legend()

# --- Right chart: Loss over time ---
ax2.plot(loss_history, color="darkorange", linewidth=2)
ax2.set_xlabel("Epoch")
ax2.set_ylabel("Mean Squared Error (Loss)")
ax2.set_title("Training Loss Curve")

plt.tight_layout()
plt.savefig("linear_regression_results.png", dpi=150)
print("\nPlot saved to linear_regression_results.png")
plt.show()
