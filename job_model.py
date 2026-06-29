class Job:
    def __init__(self, num_iterations):
        self.num_iterations = num_iterations

    def get_num_iterations(self):
        return self.num_iterations


class JobWithAsymmetricDataParallelism(Job):
    def __init__(self, global_tokens, model_parameters, num_iterations):
        super().__init__(num_iterations)
        self.job_type = 'DP'
        self.global_tokens = global_tokens  # global batch size in terms of tokens per iteration
        self.model_parameters = model_parameters  # full model size in terms of parameters, e.g., 1000 for a 100M parameter model
        self.num_iterations = num_iterations  # number of iterations to process
        self.c_opt = 10

    def __repr__(self):
        return f"Job(tokens={self.global_tokens}, params={self.model_parameters}, iterations={self.num_iterations})"

    def get_global_tokens(self):
        return self.global_tokens

    def get_model_parameters(self):
        return self.model_parameters

    def get_job_type(self):
        return self.job_type

    def get_c_opt(self):
        return self.c_opt


class JobWithAsymmetricPipelineParallelism(Job):
    def __init__(self, num_layers, k_layer, micro_batch_size, num_iterations, activation_size):
        super().__init__(num_iterations)
        self.job_type = 'PP'
        self.num_layers = num_layers  # number of transformer layers in the model
        self.k_layer = k_layer  # number of FLOPs per token per layer, e.g., 1000 for a 100M parameter model
        self.micro_batch_size = micro_batch_size  # static value
        self.num_iterations = num_iterations
        self.activation_size = activation_size  # size of activation boundary in terms of memory, e.g., 500 for a model where activations take 500MB per micro-batch

    def __repr__(self):
        return (f"Job(layers={self.num_layers}, k_layer={self.k_layer}, micro_batch_size={self.micro_batch_size}, "
                f"iterations={self.num_iterations}, activation_size={self.activation_size})")

    def get_job_type(self):
        return self.job_type

    def get_num_layers(self):
        return self.num_layers

    def get_k_layer(self):
        return self.k_layer

    def get_micro_batch_size(self):
        return self.micro_batch_size
