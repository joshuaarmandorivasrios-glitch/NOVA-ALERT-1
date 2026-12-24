"""Optimizador Adam pequeño y validado para los parámetros NumPy de Nova G0."""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np


class Adam:
    """Adam clásico con estados por parámetro y actualización atómica.

    Los parámetros se actualizan in-place únicamente después de validar todas
    las claves, formas, tipos, finitud y candidatos del paso completo.
    """

    def __init__(
        self,
        *,
        learning_rate: float = 1e-3,
        beta1: float = 0.9,
        beta2: float = 0.999,
        epsilon: float = 1e-8,
    ) -> None:
        values = {
            "learning_rate": learning_rate,
            "beta1": beta1,
            "beta2": beta2,
            "epsilon": epsilon,
        }
        for name, value in values.items():
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"{name} debe ser numérico")
            if not np.isfinite(value):
                raise ValueError(f"{name} debe ser finito")
        if learning_rate <= 0:
            raise ValueError("learning_rate debe ser > 0")
        if not 0 <= beta1 < 1:
            raise ValueError("beta1 debe estar en [0, 1)")
        if not 0 <= beta2 < 1:
            raise ValueError("beta2 debe estar en [0, 1)")
        if epsilon <= 0:
            raise ValueError("epsilon debe ser > 0")

        self.learning_rate = float(learning_rate)
        self.beta1 = float(beta1)
        self.beta2 = float(beta2)
        self.epsilon = float(epsilon)
        self.step_count = 0
        self._first_moment: dict[str, np.ndarray] = {}
        self._second_moment: dict[str, np.ndarray] = {}

    def step(
        self,
        parameters: Mapping[str, np.ndarray],
        gradients: Mapping[str, np.ndarray],
    ) -> float:
        """Aplica un paso Adam y devuelve la norma L2 global del gradiente."""
        if not isinstance(parameters, Mapping) or not isinstance(gradients, Mapping):
            raise TypeError("parameters y gradients deben ser mappings")
        if not parameters:
            raise ValueError("parameters no puede estar vacío")
        if set(parameters) != set(gradients):
            missing = sorted(set(parameters) - set(gradients))
            extra = sorted(set(gradients) - set(parameters))
            raise ValueError(f"claves de gradiente incompatibles; faltan={missing}, sobran={extra}")

        if self._first_moment and set(parameters) != set(self._first_moment):
            raise ValueError("el conjunto de parámetros cambió desde el primer paso")

        prepared: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
        squared_norm = 0.0
        for name, parameter in parameters.items():
            if not isinstance(name, str) or not name:
                raise ValueError("cada parámetro debe tener un nombre no vacío")
            if not isinstance(parameter, np.ndarray):
                raise TypeError(f"parámetro {name} debe ser ndarray")
            if parameter.dtype not in (np.dtype("float32"), np.dtype("float64")):
                raise TypeError(f"parámetro {name} debe ser float32 o float64")
            if not parameter.flags.writeable:
                raise ValueError(f"parámetro {name} no es modificable")
            if parameter.size == 0 or not np.all(np.isfinite(parameter)):
                raise ValueError(f"parámetro {name} vacío o no finito")

            gradient = np.asarray(gradients[name])
            if gradient.shape != parameter.shape:
                raise ValueError(f"gradiente {name} tiene forma incompatible")
            if not np.issubdtype(gradient.dtype, np.number) or np.issubdtype(
                gradient.dtype, np.bool_
            ):
                raise TypeError(f"gradiente {name} debe ser numérico")
            gradient64 = gradient.astype(np.float64, copy=False)
            if not np.all(np.isfinite(gradient64)):
                raise ValueError(f"gradiente {name} debe ser finito")

            first = self._first_moment.get(name)
            second = self._second_moment.get(name)
            if first is None:
                first = np.zeros_like(parameter)
                second = np.zeros_like(parameter)
            elif first.shape != parameter.shape or second.shape != parameter.shape:
                raise ValueError(f"la forma del parámetro {name} cambió")
            prepared[name] = (gradient64, first, second)
            squared_norm += float(np.sum(gradient64 * gradient64, dtype=np.float64))

        gradient_norm = float(np.sqrt(squared_norm))
        if not np.isfinite(gradient_norm):
            raise FloatingPointError("la norma global del gradiente no es finita")

        next_step = self.step_count + 1
        correction1 = 1.0 - self.beta1**next_step
        correction2 = 1.0 - self.beta2**next_step
        updates: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}

        for name, parameter in parameters.items():
            gradient, old_first, old_second = prepared[name]
            first = self.beta1 * old_first.astype(np.float64) + (1.0 - self.beta1) * gradient
            second = self.beta2 * old_second.astype(np.float64) + (1.0 - self.beta2) * (
                gradient * gradient
            )
            first_hat = first / correction1
            second_hat = second / correction2
            updated = parameter.astype(np.float64) - self.learning_rate * (
                first_hat / (np.sqrt(second_hat) + self.epsilon)
            )
            first_cast = first.astype(parameter.dtype)
            second_cast = second.astype(parameter.dtype)
            updated_cast = updated.astype(parameter.dtype)
            if not (
                np.all(np.isfinite(first_cast))
                and np.all(np.isfinite(second_cast))
                and np.all(np.isfinite(updated_cast))
            ):
                raise FloatingPointError(f"el paso Adam produciría valores no finitos: {name}")
            updates[name] = (first_cast, second_cast, updated_cast)

        # Commit atómico: ninguna matriz se modifica antes de validar todos los candidatos.
        for name, parameter in parameters.items():
            first, second, updated = updates[name]
            parameter[...] = updated
            self._first_moment[name] = first
            self._second_moment[name] = second
        self.step_count = next_step
        return gradient_norm


    def state_dict(self) -> dict:
        """Devuelve una copia independiente de hiperparámetros y momentos Adam."""
        return {
            "learning_rate": self.learning_rate,
            "beta1": self.beta1,
            "beta2": self.beta2,
            "epsilon": self.epsilon,
            "step_count": self.step_count,
            "first_moment": {name: value.copy() for name, value in self._first_moment.items()},
            "second_moment": {name: value.copy() for name, value in self._second_moment.items()},
        }

    def load_state_dict(self, state: Mapping, parameters: Mapping[str, np.ndarray]) -> None:
        """Restaura el estado solo si coincide exactamente con los parámetros."""
        if not isinstance(state, Mapping) or not isinstance(parameters, Mapping):
            raise TypeError("state y parameters deben ser mappings")
        required = {
            "learning_rate", "beta1", "beta2", "epsilon", "step_count",
            "first_moment", "second_moment",
        }
        if set(state) != required:
            raise ValueError("state Adam contiene claves incompatibles")
        candidate = Adam(
            learning_rate=state["learning_rate"],
            beta1=state["beta1"],
            beta2=state["beta2"],
            epsilon=state["epsilon"],
        )
        step_count = state["step_count"]
        if isinstance(step_count, bool) or not isinstance(step_count, int) or step_count < 0:
            raise ValueError("step_count debe ser un entero >= 0")
        first_state = state["first_moment"]
        second_state = state["second_moment"]
        if not isinstance(first_state, Mapping) or not isinstance(second_state, Mapping):
            raise TypeError("los momentos Adam deben ser mappings")
        if set(first_state) != set(second_state):
            raise ValueError("los conjuntos de momentos Adam no coinciden")
        if step_count == 0 and first_state:
            raise ValueError("un Adam sin pasos no puede contener momentos")
        if step_count > 0 and set(first_state) != set(parameters):
            raise ValueError("los momentos no coinciden con los parámetros")
        first: dict[str, np.ndarray] = {}
        second: dict[str, np.ndarray] = {}
        for name, parameter in parameters.items():
            if not isinstance(name, str) or not isinstance(parameter, np.ndarray):
                raise TypeError("parámetros inválidos al restaurar Adam")
            if step_count == 0:
                continue
            for source, destination, label in (
                (first_state[name], first, "primer"),
                (second_state[name], second, "segundo"),
            ):
                value = np.asarray(source)
                if value.shape != parameter.shape or value.dtype != parameter.dtype:
                    raise ValueError(f"momento {label} incompatible para {name}")
                if not np.all(np.isfinite(value)):
                    raise ValueError(f"momento {label} no finito para {name}")
                destination[name] = value.copy()
        self.learning_rate = candidate.learning_rate
        self.beta1 = candidate.beta1
        self.beta2 = candidate.beta2
        self.epsilon = candidate.epsilon
        self.step_count = step_count
        self._first_moment = first
        self._second_moment = second


__all__ = ["Adam"]
