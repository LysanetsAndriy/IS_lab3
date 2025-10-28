import random
import numpy as np
from PIL import Image, ImageDraw
import os
from pathlib import Path


class Individual:
    """Клас, що представляє одну особину (хромосому) - набір трикутників з порядком малювання"""

    def __init__(self, n_triangles, img_width, img_height, genome=None, drawing_order=None):
        self.n_triangles = n_triangles
        self.img_width = img_width
        self.img_height = img_height
        self.fitness = None

        if genome is None:
            self.genome = self._random_genome()
        else:
            self.genome = genome

        if drawing_order is None:
            self.drawing_order = list(range(n_triangles))
            random.shuffle(self.drawing_order)
        else:
            self.drawing_order = drawing_order

    def _random_genome(self):
        """Створює випадковий геном (набір трикутників)"""
        genome = []
        for _ in range(self.n_triangles):
            # 3 вершини: (x1, y1, x2, y2, x3, y3) - float для точності
            x1 = random.uniform(0, self.img_width)
            y1 = random.uniform(0, self.img_height)
            x2 = random.uniform(0, self.img_width)
            y2 = random.uniform(0, self.img_height)
            x3 = random.uniform(0, self.img_width)
            y3 = random.uniform(0, self.img_height)

            # Колір RGBA
            r = random.randint(0, 255)
            g = random.randint(0, 255)
            b = random.randint(0, 255)
            a = random.randint(100, 220)  # Більший діапазон для кращої прозорості

            genome.extend([x1, y1, x2, y2, x3, y3, float(r), float(g), float(b), float(a)])

        return genome

    def render(self):
        """Малює зображення на основі генома з урахуванням порядку малювання"""
        # Створюємо білий фон
        img = Image.new('RGB', (self.img_width, self.img_height), (255, 255, 255))

        # Малюємо кожен трикутник окремо з прозорістю
        for triangle_idx in self.drawing_order:
            idx = triangle_idx * 10
            x1, y1, x2, y2, x3, y3 = self.genome[idx:idx + 6]
            r, g, b, a = self.genome[idx + 6:idx + 10]

            # Конвертуємо в int для малювання
            r, g, b, a = int(r), int(g), int(b), int(a)

            # Створюємо окремий прозорий шар для кожного трикутника
            overlay = Image.new('RGBA', (self.img_width, self.img_height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(overlay)

            points = [(x1, y1), (x2, y2), (x3, y3)]
            draw.polygon(points, fill=(r, g, b, a))

            # Накладаємо трикутник з прозорістю
            img = Image.alpha_composite(img.convert('RGBA'), overlay).convert('RGB')

        return img


class GeneticAlgorithm:
    """Головний клас генетичного алгоритму"""

    def __init__(self, target_path, n_triangles=50, population_size=100,
                 mutation_rate=0.01, tournament_size=3, elite_size=2):
        self.target_img = Image.open(target_path).convert('RGB')
        self.target_img = self.target_img.resize((80, 120), Image.Resampling.LANCZOS)
        self.img_width, self.img_height = self.target_img.size

        self.target_array = np.array(self.target_img)

        self.n_triangles = n_triangles
        self.population_size = population_size
        self.mutation_rate = mutation_rate
        self.tournament_size = tournament_size
        self.elite_size = elite_size
        self.generation = 0

        self.population = [
            Individual(n_triangles, self.img_width, self.img_height)
            for _ in range(population_size)
        ]

        self.output_dir = Path("evolution_progress")
        self.output_dir.mkdir(exist_ok=True)

    def calculate_fitness(self, individual):
        """Обчислює fitness особини"""
        generated_img = individual.render()
        generated_array = np.array(generated_img)

        diff = self.target_array.astype(np.float32) - generated_array.astype(np.float32)
        loss = np.mean(diff ** 2)

        fitness = 1.0 / (1.0 + loss)

        return fitness

    def evaluate_population(self):
        """Обчислює fitness для всієї популяції"""
        for individual in self.population:
            individual.fitness = self.calculate_fitness(individual)

    def tournament_selection(self):
        """Турнірний відбір"""
        tournament = random.sample(self.population, self.tournament_size)
        return max(tournament, key=lambda ind: ind.fitness)

    def crossover(self, parent1, parent2):
        """Схрещування з Order Crossover для порядку"""
        crossover_point = random.randint(1, self.n_triangles - 1)
        genes_per_triangle = 10
        split_index = crossover_point * genes_per_triangle

        child_genome = parent1.genome[:split_index] + parent2.genome[split_index:]
        child_order = self._order_crossover(parent1.drawing_order, parent2.drawing_order)

        return Individual(self.n_triangles, self.img_width, self.img_height,
                          child_genome, child_order)

    def _order_crossover(self, order1, order2):
        """Order Crossover (OX) для перестановок"""
        size = len(order1)
        start = random.randint(0, size - 1)
        end = random.randint(start + 1, size)

        child = [None] * size
        child[start:end] = order1[start:end]

        parent2_filtered = [item for item in order2 if item not in child]

        idx = 0
        for i in range(size):
            if child[i] is None:
                child[i] = parent2_filtered[idx]
                idx += 1

        return child

    def mutate(self, individual):
        """Адаптивна повзуча мутація + swap mutation для порядку"""
        # Адаптивна мутація - більше на початку, менше в кінці
        mutation_strength = 1.0 - (self.generation / 4000.0)
        mutation_strength = max(0.3, mutation_strength)

        for i in range(len(individual.genome)):
            if random.random() < self.mutation_rate:
                gene_type = i % 10

                if gene_type < 6:  # Координати
                    if gene_type % 2 == 0:  # x
                        max_val = self.img_width
                    else:  # y
                        max_val = self.img_height

                    # Адаптивна мутація з Гауссовим розподілом
                    mutation = random.gauss(0, max_val * 0.05 * mutation_strength)
                    individual.genome[i] = np.clip(individual.genome[i] + mutation, 0, max_val)

                elif gene_type < 9:  # Колір (R, G, B)
                    mutation = random.gauss(0, 20 * mutation_strength)
                    individual.genome[i] = np.clip(individual.genome[i] + mutation, 0, 255)

                else:  # Прозорість (A)
                    mutation = random.gauss(0, 15 * mutation_strength)
                    individual.genome[i] = np.clip(individual.genome[i] + mutation, 100, 220)

        # Swap Mutation для порядку
        if random.random() < self.mutation_rate * 8:
            idx1, idx2 = random.sample(range(self.n_triangles), 2)
            individual.drawing_order[idx1], individual.drawing_order[idx2] = \
                individual.drawing_order[idx2], individual.drawing_order[idx1]

    def get_best_individual(self):
        """Повертає найкращу особину"""
        return max(self.population, key=lambda ind: ind.fitness)

    def evolve(self, generations):
        """Основний цикл еволюції"""
        print(f"Початок еволюції: {generations} поколінь")
        print(f"Розмір популяції: {self.population_size}")
        print(f"Кількість трикутників: {self.n_triangles}")
        print(f"Розмір зображення: {self.img_width}x{self.img_height}")
        print(f"Покращення: float координати, адаптивна мутація, краща прозорість")
        print("-" * 60)

        self.evaluate_population()

        for generation in range(generations):
            self.generation = generation

            new_population = []

            elite = sorted(self.population, key=lambda ind: ind.fitness, reverse=True)[:self.elite_size]
            new_population.extend(elite)

            while len(new_population) < self.population_size:
                parent1 = self.tournament_selection()
                parent2 = self.tournament_selection()

                child = self.crossover(parent1, parent2)
                self.mutate(child)

                new_population.append(child)

            self.population = new_population
            self.evaluate_population()

            best = self.get_best_individual()
            avg_fitness = sum(ind.fitness for ind in self.population) / self.population_size

            if generation % 10 == 0:
                print(
                    f"Покоління {generation:4d} | Найкращий fitness: {best.fitness:.6e} | Середній: {avg_fitness:.6e}")

            if generation % 100 == 0 or generation == generations - 1:
                best_img = best.render()
                output_path = self.output_dir / f"generation_{generation:05d}.png"
                best_img.save(output_path)
                print(f"  → Збережено: {output_path}")

        best = self.get_best_individual()
        best_img = best.render()
        final_path = "result.png"
        best_img.save(final_path)
        print("-" * 60)
        print(f"Еволюція завершена!")
        print(f"Фінальний результат збережено: {final_path}")
        print(f"Фінальний fitness: {best.fitness:.6e}")

        return best


def main():
    TARGET_IMAGE = "mona_lisa.png"
    N_TRIANGLES = 80
    POPULATION_SIZE = 400
    GENERATIONS = 4000
    MUTATION_RATE = 0.1
    TOURNAMENT_SIZE = 3
    ELITE_SIZE = 2

    if not os.path.exists(TARGET_IMAGE):
        print(f"ПОМИЛКА: Файл '{TARGET_IMAGE}' не знайдено!")
        return

    ga = GeneticAlgorithm(
        target_path=TARGET_IMAGE,
        n_triangles=N_TRIANGLES,
        population_size=POPULATION_SIZE,
        mutation_rate=MUTATION_RATE,
        tournament_size=TOURNAMENT_SIZE,
        elite_size=ELITE_SIZE
    )

    best_individual = ga.evolve(GENERATIONS)


if __name__ == "__main__":
    main()