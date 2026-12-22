# Extrait NON MODIFIE de allenai/Emo_1b14b_1T modeling_emo.py (Apache 2.0)
# revision 007852b1e3d22222f8ee03c6a53fa30e47898dcb, classes EmoMLP et EmoSparseMoeBlock
from typing import Optional
import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers.activations import ACT2FN


class EmoMLP(nn.Module):
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.hidden_size = config.hidden_size
        self.intermediate_size = config.intermediate_size
        self.gate_proj = nn.Linear(self.hidden_size, self.intermediate_size, bias=False)
        self.up_proj = nn.Linear(self.hidden_size, self.intermediate_size, bias=False)
        self.down_proj = nn.Linear(self.intermediate_size, self.hidden_size, bias=False)
        self.act_fn = ACT2FN[config.hidden_act]
        # Some densefirst models were accidentally trained with bias=True on dense MLPs
        # (OLMo Core's FeedForwardConfig defaults bias to True when not explicitly set).
        # We support loading those weights here.
        dense_mlp_bias = getattr(config, "dense_mlp_bias", False)
        if dense_mlp_bias:
            del self.gate_proj
            del self.up_proj
            del self.down_proj
            self.gate_proj = nn.Linear(self.hidden_size, self.intermediate_size, bias=True)
            self.up_proj = nn.Linear(self.hidden_size, self.intermediate_size, bias=True)
            self.down_proj = nn.Linear(self.intermediate_size, self.hidden_size, bias=True)

    def forward(self, x):
        down_proj = self.down_proj(self.act_fn(self.gate_proj(x)) * self.up_proj(x))
        return down_proj


class EmoSparseMoeBlock(nn.Module):
    def __init__(
        self,
        config,
        num_experts: int,
        num_shared_experts: int,
        always_active_experts: Optional[list[int]] = None,
    ):
        super().__init__()
        self.top_k = config.num_experts_per_tok
        self.norm_topk_prob = config.norm_topk_prob

        self.num_shared_experts = num_shared_experts
        self.always_active_experts = always_active_experts
        self.num_experts = num_experts
        self.gate = nn.Linear(config.hidden_size, self.num_experts, bias=False)
        # Expert MLPs should never use dense_mlp_bias (that's only for dense FFN layers)
        import copy

        expert_config = copy.copy(config)
        expert_config.dense_mlp_bias = False
        self.experts = nn.ModuleList([EmoMLP(expert_config) for _ in range(self.num_experts)])

    def _get_top_k_with_always_active(
        self, scores: torch.Tensor
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """
        Select top-k experts where always_active_experts are always included.
        Softmax is computed over all experts, then always-active are masked out for topk selection.
        """
        always_active = self.always_active_experts
        num_always_active = len(always_active)
        routed_top_k = self.top_k - num_always_active

        # Mask out always-active experts so they aren't selected by topk.
        masked_scores = scores.clone()
        masked_scores[:, always_active] = float("-inf")

        # Select top-(top_k - num_always_active) from the remaining experts.
        if routed_top_k == 1:
            _, routed_indices = masked_scores.max(dim=-1, keepdim=True)
        else:
            _, routed_indices = torch.topk(masked_scores, routed_top_k, dim=-1)

        # Gather actual weights from original (unmasked) scores.
        routed_weights = scores.gather(-1, routed_indices)

        # Build always-active indices and weights.
        always_active_tensor = torch.tensor(
            always_active, device=scores.device, dtype=routed_indices.dtype
        )
        always_active_indices = always_active_tensor.unsqueeze(0).expand(
            scores.shape[0], num_always_active
        )
        always_active_weights = scores.gather(-1, always_active_indices)

        # Concatenate: always-active first, then routed.
        selected_experts = torch.cat([always_active_indices, routed_indices], dim=-1)
        routing_weights = torch.cat([always_active_weights, routed_weights], dim=-1)

        return routing_weights, selected_experts

    def forward(self, hidden_states: torch.Tensor) -> torch.Tensor:
        batch_size, sequence_length, hidden_dim = hidden_states.shape
        hidden_states = hidden_states.view(-1, hidden_dim)
        # router_logits: (batch * sequence_length, n_experts)
        router_logits = self.gate(hidden_states)

        if self.always_active_experts is not None and len(self.always_active_experts) > 0:
            # Use masking approach: softmax over all experts, mask always-active for topk
            routing_weights = F.softmax(router_logits, dim=1, dtype=torch.float)
            routing_weights, selected_experts = self._get_top_k_with_always_active(routing_weights)
        elif self.num_shared_experts > 0:
            # Legacy path: shared experts are the last N experts
            # split the router logits into shared and unshared experts
            router_logits_standard = router_logits[
                :, : -self.num_shared_experts
            ]  # (batch * sequence_length, n_experts - num_shared_experts)
            router_logits_shared = router_logits[
                :, -self.num_shared_experts :
            ]  # (batch * sequence_length, num_shared_experts)

            # compute the routing weights for the standard experts and shared experts separately
            routing_weights_standard = F.softmax(router_logits_standard, dim=1, dtype=torch.float)
            routing_weights_shared = F.softmax(router_logits_shared, dim=1, dtype=torch.float)

            # select the routing weights and experts for the standard experts and shared experts separately
            routing_weights_standard, selected_experts_standard = torch.topk(
                routing_weights_standard, self.top_k - self.num_shared_experts, dim=-1
            )
            routing_weights_shared, selected_experts_shared = torch.topk(
                routing_weights_shared, self.num_shared_experts, dim=-1
            )

            # concatenate the routing weights and selected experts for the standard experts and shared experts
            routing_weights = torch.cat([routing_weights_standard, routing_weights_shared], dim=1)
            selected_experts = torch.cat(
                [
                    selected_experts_standard,
                    selected_experts_shared + (self.num_experts - self.num_shared_experts),
                ],
                dim=1,
            )  # we need to add the offset to the selected experts for the shared experts since they are at the end of the router logits

            # make sure there are self.top_k experts selected in total
            assert (
                routing_weights.shape
                == selected_experts.shape
                == (batch_size * sequence_length, self.top_k)
            ), f"routing_weights and selected_experts should have the same shape of (batch_size * sequence_length, self.top_k), but got {routing_weights.shape} and {selected_experts.shape}"
        else:
            routing_weights = F.softmax(router_logits, dim=1, dtype=torch.float)
            routing_weights, selected_experts = torch.topk(routing_weights, self.top_k, dim=-1)

        if self.norm_topk_prob:
            if self.num_shared_experts > 0 or (
                self.always_active_experts is not None and len(self.always_active_experts) > 0
            ):
                raise NotImplementedError(
                    "norm_topk_prob is not implemented for the case where num_shared_experts > 0 or always_active_experts is set"
                )
            routing_weights /= routing_weights.sum(dim=-1, keepdim=True)

        # we cast back to the input dtype
        routing_weights = routing_weights.to(hidden_states.dtype)

        final_hidden_states = torch.zeros(
            (batch_size * sequence_length, hidden_dim),
            dtype=hidden_states.dtype,
            device=hidden_states.device,
        )

        # One hot encode the selected experts to create an expert mask
        # this will be used to easily index which expert is going to be selected
        expert_mask = torch.nn.functional.one_hot(
            selected_experts, num_classes=self.num_experts
        ).permute(2, 1, 0)

        # Loop over all available experts in the model and perform the computation on each expert
        for expert_idx in range(self.num_experts):
            expert_layer = self.experts[expert_idx]
            idx, top_x = torch.where(expert_mask[expert_idx])

            # Index the correct hidden states and compute the expert hidden state for
            # the current expert. We need to make sure to multiply the output hidden
            # states by `routing_weights` on the corresponding tokens (top-1 and top-2)
            current_state = hidden_states[None, top_x].reshape(-1, hidden_dim)
            current_hidden_states = expert_layer(current_state) * routing_weights[top_x, idx, None]

            # However `index_add_` only support torch tensors for indexing so we'll use
            # the `top_x` tensor here.
            final_hidden_states.index_add_(0, top_x, current_hidden_states.to(hidden_states.dtype))
        final_hidden_states = final_hidden_states.reshape(batch_size, sequence_length, hidden_dim)
        return final_hidden_states, router_logits


