import type { Order } from "./types.ts";

export class OrderStore {
  private orders: Order[] = [];
  rowsRead = 0; // counts rows pulled out of the store, to make load visible in tests

  constructor(initial: Order[] = []) {
    this.orders = [...initial];
  }

  async add(order: Order): Promise<void> {
    this.orders.push(order);
  }

  async findById(id: string): Promise<Order | undefined> {
    const found = this.orders.find((o) => o.id === id);
    if (found) this.rowsRead++;
    return found;
  }

  async findByCustomer(customerId: string): Promise<Order[]> {
    const found = this.orders.filter((o) => o.customerId === customerId);
    this.rowsRead += found.length;
    return found;
  }
}
