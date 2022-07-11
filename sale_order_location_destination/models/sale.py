# -*- coding: utf-8 -*-
# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models, _

import logging

_logger = logging.getLogger(__name__)


class SaleOrder(models.Model):
    _inherit = "sale.order"

    picking_planned_ids = fields.One2many('sale.order.picking.planner', 'sale_order_id', 'Planned delivery')
    picking_planned = fields.Integer('Picking planned count', compute='_compute_picking_planned')
    view_toggle = fields.Selection([
        ('standard', _('Standard')),
    ], string='Switch', default='standard')

    # @api.multi
    # def _compute_view_toggle(self):
    #     for record in self:
    #         _logger.info('TOGGLE %s' % record.view_toggle)
    #         if not record.view_toggle:
    #             record.view_toggle = 'standard'

    @api.multi
    @api.depends('view_toggle', 'picking_planned_ids')
    def toggle_view_toggle(self):
        for record in self:
            data_selection = dict(self._fields['view_toggle'].selection)
            k = data_selection.keys()
            inx = list(k).index(record.view_toggle)
            if inx == len(k) - 1:
                inx = 0
            else:
                inx += 1
            if len(k) == 1:
                inx = 0
            record.view_toggle = list(k)[inx]
            _logger.info("DICT %s:%s:%s::%s" % (data_selection, inx, k, record.view_toggle))

    @api.multi
    def rebuild_planning(self):
        for record in self:
            if record.picking_planned_ids:
                record.picking_planned_ids = False
            if record.picking_ids:
                for line in record.order_line:
                    for move_line in line.move_ids:
                        self.env['sale.order.picking.planner'].create_update_planning(
                            partner_dest_id=move_line.picking_id.partner_id,
                            sale_line_id=line,
                            picking_id=move_line.picking_id)
            else:
                for line in record.order_line:
                    for partner_shipping_id in record.partner_id.child_ids.filtered(lambda r: r.type == 'delivery'):
                        self.env['sale.order.picking.planner'].create_update_planning(partner_shipping_id, line)

    @api.multi
    def _compute_picking_planned(self):
        for record in self:
            record.picking_planned = len(record.picking_planned_ids.ids)

    # @api.multi
    # def unlink(self):
    #     for record in self:
    #         if len(record.picking_planned_ids.ids) > 0:
    #             record.picking_planned_ids.unlink()
    #     return super(SaleOrder, self).unlink()
