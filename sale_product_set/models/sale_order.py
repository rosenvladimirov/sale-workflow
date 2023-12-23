#  Part of Odoo. See LICENSE file for full copyright and licensing details.
import logging

from odoo import api, fields, models, SUPERUSER_ID, _, Command
from odoo.tools import groupby

_logger = logging.getLogger(__name__)


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    product_set_ids = fields.Many2many('sale.product.set',
                                       compute="_compute_product_set_ids",
                                       string="Product sets")

    @api.depends('order_line')
    def _compute_product_set_ids(self):
        compensation_product_id = self.with_company(self.env.company). \
            env.ref('product_set.compensation_product', raise_if_not_found=False).id
        for record in self:
            record.product_set_ids = False
            product_set_ids = {}
            if not record.id:
                continue

            order_lines = record.order_line
            # for ln in order_lines:
            #     _logger.info(f"record: {ln.read(['display_type'])[0]}:{record.exists()}")

            for product_set_section_id, lines in groupby(order_lines.sorted(lambda r: r.product_set_section_id.id),
                                                         key=lambda r: r.product_set_section_id):
                if not product_set_section_id:
                    continue
                product_set_id = product_set_section_id.product_set_id
                quantity = sum([sl.quantity for sl in product_set_id.set_line_ids.
                               filtered(lambda r: r.product_id.id == compensation_product_id)]) or 1.0

                total_quantity = {
                    'amount': 0.0,
                    'quantity': quantity,
                    'section_quantity': 0.0,
                }
                for order_line_id in lines:
                    if order_line_id.qty_delivered != 0.0 and order_line_id.invoice_status == 'invoiced':
                        total_quantity['amount'] += order_line_id.untaxed_amount_invoiced
                    else:
                        total_quantity['amount'] += order_line_id.price_subtotal
                    if order_line_id.product_id.id == compensation_product_id:
                        if order_line_id.qty_delivered != 0.0 and order_line_id.invoice_status == 'invoiced':
                            total_quantity['section_quantity'] += order_line_id.qty_delivered
                        else:
                            total_quantity['section_quantity'] += order_line_id.product_uom_qty
                product_set_section_id.write(
                    product_set_section_id._get_update_product_set_section_values(total_quantity)
                )
                if not product_set_ids.get(product_set_id):
                    product_set_ids[product_set_id] = {
                        'amount': 0.0,
                        'quantity': quantity,
                        'section_quantity': 0.0,
                    }
                product_set_ids[product_set_id].update({
                    'amount': product_set_ids[product_set_id]['amount'] + total_quantity['amount'],
                    'section_quantity': product_set_ids[product_set_id]['section_quantity'] + total_quantity['section_quantity'],
                })

            for product_set_id, total_quantity in product_set_ids.items():
                record.product_set_ids |= self.env['sale.product.set'].create(
                    record.product_set_ids._get_sale_product_set_value(
                        record,
                        product_set_id,
                        total_quantity['amount'],
                        total_quantity['section_quantity'] / total_quantity['quantity'],
                    )
                )
