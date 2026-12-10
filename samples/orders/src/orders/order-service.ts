import type { Order } from "./types.ts";
import type { OrderStore } from "./store.ts";

export class OrderService {
  private store: OrderStore;

  constructor(store: OrderStore) {
    this.store = store;
  }

  async getOrder(id: string): Promise<Order | undefined> {
    return this.store.findById(id);
  }
}
