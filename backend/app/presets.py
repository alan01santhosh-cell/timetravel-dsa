"""Built-in DSA algorithm presets with default inputs."""

from __future__ import annotations

from app.models import PresetAlgorithm


PRESETS: list[PresetAlgorithm] = [
    PresetAlgorithm(
        id="binary_search",
        name="Binary Search",
        category="Search",
        expected_complexity="O(log n)",
        description="Iterative binary search on a sorted array.",
        func_name="binary_search",
        code='''def binary_search(arr, target):
    left = 0
    right = len(arr) - 1
    while left <= right:
        mid = (left + right) // 2
        if arr[mid] == target:
            return mid
        elif arr[mid] < target:
            left = mid + 1
        else:
            right = mid - 1
    return -1
''',
        default_inputs={
            "arr": [2, 5, 8, 12, 16, 23, 38, 56, 72, 91],
            "target": 23,
        },
    ),
    PresetAlgorithm(
        id="quicksort",
        name="QuickSort",
        category="Sorting",
        expected_complexity="O(n log n)",
        description="In-place Lomuto-partition QuickSort.",
        func_name="quicksort",
        code='''def quicksort(arr):
    def _partition(low, high):
        pivot = arr[high]
        i = low - 1
        for j in range(low, high):
            if arr[j] <= pivot:
                i += 1
                arr[i], arr[j] = arr[j], arr[i]
        arr[i + 1], arr[high] = arr[high], arr[i + 1]
        return i + 1

    def _sort(low, high):
        if low < high:
            pi = _partition(low, high)
            _sort(low, pi - 1)
            _sort(pi + 1, high)

    _sort(0, len(arr) - 1)
    return arr
''',
        default_inputs={
            "arr": [38, 27, 43, 3, 9, 82, 10],
        },
    ),
    PresetAlgorithm(
        id="mergesort",
        name="MergeSort",
        category="Sorting",
        expected_complexity="O(n log n)",
        description="Top-down recursive MergeSort.",
        func_name="mergesort",
        code='''def mergesort(arr):
    if len(arr) <= 1:
        return arr
    mid = len(arr) // 2
    left = mergesort(arr[:mid])
    right = mergesort(arr[mid:])
    merged = []
    i = 0
    j = 0
    while i < len(left) and j < len(right):
        if left[i] <= right[j]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged
''',
        default_inputs={
            "arr": [38, 27, 43, 3, 9, 82, 10],
        },
    ),
    PresetAlgorithm(
        id="bubble_sort",
        name="Bubble Sort",
        category="Sorting",
        expected_complexity="O(n^2)",
        description="Quadratic comparison sort useful for O(n^2) profiling.",
        func_name="bubble_sort",
        code='''def bubble_sort(arr):
    n = len(arr)
    for i in range(n):
        for j in range(0, n - i - 1):
            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
    return arr
''',
        default_inputs={
            "arr": [64, 34, 25, 12, 22, 11, 90],
        },
    ),
    PresetAlgorithm(
        id="two_sum",
        name="Two Sum",
        category="Hashing",
        expected_complexity="O(n)",
        description="Single-pass hash map lookup for pair summing to target.",
        func_name="two_sum",
        code='''def two_sum(arr, target):
    seen = {}
    for i, num in enumerate(arr):
        complement = target - num
        if complement in seen:
            return [seen[complement], i]
        seen[num] = i
    return []
''',
        default_inputs={
            "arr": [2, 7, 11, 15, 3, 6],
            "target": 9,
        },
    ),
    PresetAlgorithm(
        id="bfs",
        name="Breadth-First Search (BFS)",
        category="Graph",
        expected_complexity="O(n)",
        description="Level-order graph traversal using a queue.",
        func_name="bfs",
        code='''from collections import deque

def bfs(graph, start):
    visited = []
    seen = set([start])
    queue = deque([start])
    while queue:
        node = queue.popleft()
        visited.append(node)
        for neighbor in graph.get(node, []):
            if neighbor not in seen:
                seen.add(neighbor)
                queue.append(neighbor)
    return visited
''',
        default_inputs={
            "graph": {
                "A": ["B", "C"],
                "B": ["D", "E"],
                "C": ["F"],
                "D": [],
                "E": ["F"],
                "F": [],
            },
            "start": "A",
        },
    ),
    PresetAlgorithm(
        id="dfs",
        name="Depth-First Search (DFS)",
        category="Graph",
        expected_complexity="O(n)",
        description="Recursive depth-first traversal on an adjacency list.",
        func_name="dfs",
        code='''def dfs(graph, start):
    visited = []
    seen = set()

    def _visit(node):
        seen.add(node)
        visited.append(node)
        for neighbor in graph.get(node, []):
            if neighbor not in seen:
                _visit(neighbor)

    _visit(start)
    return visited
''',
        default_inputs={
            "graph": {
                "A": ["B", "C"],
                "B": ["D", "E"],
                "C": ["F"],
                "D": [],
                "E": ["F"],
                "F": [],
            },
            "start": "A",
        },
    ),
]


PRESETS_BY_ID: dict[str, PresetAlgorithm] = {preset.id: preset for preset in PRESETS}
