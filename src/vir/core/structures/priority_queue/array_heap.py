from typing import final, override

import numba as nb
import numpy as np

from vir.core.base.jit import from_dtype, jitclass
from vir.core.base.meta import cache
from vir.core.base.misc import lexicographic_is_less, stringify_1d_array
from vir.core.base.numeric_types import (
    Integer,
    Matrix,
    RealSequence,
    StandardFloat,
    StandardInt,
    Vector,
    array_value,
    at1,
)


@cache
def get_array_heap_1d_items_jitclass_direct[T: StandardInt | StandardFloat](data_type: type[T]):
    '''
    Creates a Heap class that stores indices in the heap structure.
    Puts the user data directly in the array heap, requiring sift up/down to shuffle user data directly all the time.
    '''

    data_type_numba = from_dtype(data_type)

    spec = (
        ('capacity', nb.int64),
        ('item_size', nb.int64),
        ('size', nb.int64),
        ('heap', data_type_numba[:, :]),
        ('output', data_type_numba[:]),  # reusable output array
        ('buffer', data_type_numba[:]),  # reusable buffer for swaps
    )

    @final
    @jitclass(spec)
    class ArrayHeap1Direct:
        def __init__(self, capacity: int, item_size: int):
            self.capacity: int = capacity
            self.item_size: int = item_size
            self.size: int = 0
            self.heap: Matrix[T] = np.empty((capacity, item_size), dtype=data_type)
            self.output: Vector[T] = np.empty(item_size, dtype=data_type)
            self.buffer: Vector[T] = np.empty(item_size, dtype=data_type)

        def heappush(self, item: RealSequence) -> None:
            if self.size >= self.capacity:
                raise IndexError("Heap is full")
            self.heap[self.size] = array_value(item)
            self.size += 1
            self._siftdown(0, self.size - 1)

        def heappop(self) -> Vector[T]:
            if self.size == 0:
                raise IndexError("Pop from empty heap")
            lastelt = self.heap[self.size - 1, :]
            self.size -= 1
            if self.size > 0:
                self.output[:] = self.heap[0, :]
                self.heap[0] = lastelt
                self._siftup(0, self.size)
                return self.output
            return lastelt

        def heappeek(self) -> Vector[T]:
            if self.size == 0:
                raise IndexError("Peek from empty heap")
            return self.heap[0, :]  # Return reference

        def heapreplace(self, item: RealSequence):
            if self.size == 0:
                raise IndexError("Replace from empty heap")
            self.output[:] = self.heap[0, :]
            self.heap[0] = array_value(item)
            self._siftup(0, self.size)
            return self.output

        def heappushpop(self, item: RealSequence):
            if self.size > 0 and lexicographic_is_less(self.heap[0, :], item):
                item, self.heap[0] = self.heap[0, :], array_value(item)
                self._siftup(0, self.size)
            return item

        def heapify(self):
            for i in range(self.size // 2 - 1, -1, -1):
                self._siftup(i, self.size)

        def _siftdown(self, startpos: Integer, pos: Integer) -> None:
            self.buffer[:] = self.heap[pos, :]
            while pos > startpos:
                parentpos = (pos - 1) >> 1
                parent = self.heap[parentpos, :]
                if lexicographic_is_less(self.buffer, parent):
                    self.heap[pos] = parent
                    pos = parentpos
                    continue
                break
            self.heap[pos] = self.buffer

        def _siftup(self, pos: Integer, endpos: Integer) -> None:
            startpos = pos
            self.buffer[:] = self.heap[pos, :]
            childpos = 2 * pos + 1
            while childpos < endpos:
                rightpos = childpos + 1
                if rightpos < endpos and not lexicographic_is_less(self.heap[childpos, :], self.heap[rightpos, :]):
                    childpos = rightpos
                self.heap[pos] = self.heap[childpos, :]
                pos = childpos
                childpos = 2 * pos + 1
            self.heap[pos] = self.buffer
            self._siftdown(startpos, pos)

        def __getitem__(self, index: Integer) -> Vector[T]:
            if index == 0:
                if self.size == 0:
                    raise IndexError("Index out of range for empty heap")
                # Return reference, not a copy
                return self.heap[0, :]
            raise IndexError("Only index 0 is supported")

        def __len__(self):
            return self.size

        @override
        def __str__(self) -> str:
            return '[' + ', '.join([stringify_1d_array(self.heap[i, :]) for i in range(self.size)]) + ']'

        insert = heappush

        def pop(self, index: Integer = 0) -> Vector[T]:
            if index == 0:
                return self.heappop()
            raise IndexError("Only index 0 is supported for pop")

    return ArrayHeap1Direct


@cache
def get_array_heap_1d_items_jitclass_indirect[T: StandardInt | StandardFloat](data_type: type[T]):
    """
    Creates a Heap class that stores indices in the heap structure,
    referencing a separate data array.
    """
    data_type_numba = from_dtype(data_type)

    spec = [
        ('capacity', nb.int64),
        ('item_size', nb.int64),
        ('size', nb.int64),
        ('heap', nb.int64[:]),  # Stores indices (the tree)
        ('data', data_type_numba[:, :]),  # Stores actual data
        ('free_list', nb.int64[:]),  # Stack of available data slots
        ('free_list_top', nb.int64),  # Top pointer for free list
    ]

    @final
    @jitclass(spec)
    class ArrayHeap1Indirect:
        def __init__(self, capacity: int, item_size: int):
            self.capacity: int = capacity
            self.item_size: int = item_size
            self.size: int = 0

            # The heap structure (stores indices into self.data)
            self.heap: Vector[np.int64] = np.empty(capacity, dtype=np.int64)

            # The data storage
            self.data: Matrix[T] = np.empty((capacity, item_size), dtype=data_type)

            # Initialize free list
            self.free_list: Vector[np.int64] = np.empty(capacity, dtype=np.int64)
            for i in range(capacity):
                self.free_list[i] = capacity - 1 - i
            self.free_list_top: int = capacity

        def _alloc_node(self, item: RealSequence):
            """Pop a free slot index and fill it with data."""
            if self.free_list_top == 0:
                raise IndexError("Heap capacity exceeded")
            self.free_list_top -= 1
            idx = at1(self.free_list, self.free_list_top)
            self.data[idx] = array_value(item)
            return idx

        def _free_node(self, idx: Integer) -> None:
            """Push an index back onto the free list."""
            self.free_list[self.free_list_top] = idx
            self.free_list_top += 1

        def heappush(self, item: RealSequence) -> None:
            if self.size >= self.capacity:
                raise IndexError("Heap is full")

            # 1. Store data in a fixed location
            data_idx = self._alloc_node(item)

            # 2. Add that index to the end of the heap
            self.heap[self.size] = data_idx
            self.size += 1

            # 3. Sift the index up
            self._siftdown(0, self.size - 1)

        def heappop(self) -> Vector[T]:
            if self.size == 0:
                raise IndexError("Pop from empty heap")

            # 1. Get the index currently at the root
            root_data_idx = at1(self.heap, 0)

            # 2. Copy the data to return it (since we are about to free the slot)
            # Actually copy not necessary because we let the user define ownership of the data
            return_item = self.data[root_data_idx, :]

            # 3. Free the data slot
            self._free_node(root_data_idx)

            # 4. Move the last element to the root
            self.size -= 1
            if self.size > 0:
                last_data_idx = at1(self.heap, self.size)
                self.heap[0] = last_data_idx
                self._siftup(0, self.size)

            return return_item

        def heappeek(self) -> Vector[T]:
            if self.size == 0:
                raise IndexError("Peek from empty heap")
            # Retrieve data using the root index
            return self.data[self.heap[0], :]

        def _siftdown(self, startpos: Integer, pos: Integer) -> None:
            """
            'siftdown' in Python heapq terminology actually means bubbling the
            newly added item *up* towards the root (index 0).
            """
            new_item_idx = at1(self.heap, pos)
            # We look up the actual values to compare
            new_item_val = self.data[new_item_idx, :]

            while pos > startpos:
                parentpos = (pos - 1) >> 1
                parent_idx = at1(self.heap, parentpos)
                parent_val = self.data[parent_idx, :]

                if lexicographic_is_less(new_item_val, parent_val):
                    self.heap[pos] = parent_idx
                    pos = parentpos
                    continue
                break
            self.heap[pos] = new_item_idx

        def _siftup(self, pos: Integer, endpos: Integer) -> None:
            """
            'siftup' in Python heapq terminology means taking the item at 'pos'
            and sinking it down the tree to its correct position.
            """
            startpos = pos
            new_item_idx = at1(self.heap, pos)
            # new_item_val = self.data[new_item_idx] # AI code had this line but the var is unused

            childpos = 2 * pos + 1
            while childpos < endpos:
                rightpos = childpos + 1
                # Compare the two children via lookups
                child_idx = at1(self.heap, childpos)
                if rightpos < endpos:
                    right_idx = at1(self.heap, rightpos)
                    if not lexicographic_is_less(self.data[child_idx, :], self.data[right_idx, :]):
                        childpos = rightpos
                        child_idx = right_idx

                # Move child index up
                self.heap[pos] = child_idx
                pos = childpos
                childpos = 2 * pos + 1

            self.heap[pos] = new_item_idx
            # Standard optimization: bubble up just in case we went too far down
            self._siftdown(startpos, pos)

        def __len__(self):
            return self.size

        @override
        def __str__(self) -> str:
            # Helper to visualize; reconstructs the heap in list form
            items: list[str] = []
            for i in range(self.size):
                items.append(stringify_1d_array(self.data[self.heap[i], :]))
            return '[' + ', '.join(items) + ']'

        # Aliases
        insert = heappush

        def pop(self, index: Integer = 0) -> Vector[T]:
            if index == 0:
                return self.heappop()
            raise IndexError("Only index 0 is supported for pop")

    return ArrayHeap1Indirect


get_array_heap_1d_items_jitclass = get_array_heap_1d_items_jitclass_indirect
